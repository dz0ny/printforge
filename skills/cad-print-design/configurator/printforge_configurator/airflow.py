"""Airflow of a fan-cooled enclosure, reduced to a side section. Needs numpy.

A model describes its enclosure with an airflow() hook that returns a dict, all lengths in mm:

    {"width": 293,                       # Inside width, across the section.
     "box": (u0, v0, u1, v1),            # The inside of the enclosure in the section, u to the back and v up.
     "axes": ("depth", "height"),
     "room": 25,                         # Room temperature in °C.
     "openings": [{"name", "side", "span": (a, b), "area": mm2, "k": 2.6}],
     "fans": [{"name", "side", "span": (a, b), "flow": m3/h, "pressure": Pa, "out": True}],
     "blocks": [{"name", "box": (u0, v0, u1, v1), "fill": 0..1, "watts": 0, "color": "#rrggbb",
                 "through": {"flow": m3/h, "inlet": side, "outlet": side}}]}

A side is "front" (low u), "back", "bottom" (low v) or "top". The fill of a block is the share of the width it takes.

The solve has three steps, each a model and none a measurement:
1. A balance of signed port flows in one chamber. Fans can have a rated pq curve (m3/h, Pa), speed ratio,
   parallel count and series losses. Optional buoyancy changes the port pressure with height.
2. A flow field in the section for those flows, without inertia: it shows the paths, not jets or eddies.
3. The air temperature carried along that field, with mixing between neighbours and optional wall conductance.
   With walls, rise is the flow-weighted rise at the air outlets. The two heat rates are in watts.
   Set area_weighted_around to use exposed face areas with an otherwise original spec. New fan or chamber
   physics also enables this average. Resistance bands reuse the nominal temperature column.
"""
import math

RHO, CP = 1.2, 1005.0     # Air: density in kg/m3 and heat capacity in J/(kg K).
K_SHARP = 2.6             # Loss of a sharp-edged opening on its own velocity, a discharge coefficient of 0.62.
MIXING = 2e-4             # Mixing between neighbouring cells in m2/s, ten times the diffusivity of still air.
SIDES = ("front", "back", "bottom", "top")


def mesh_loss(open_share):
    """Idelchik loss coefficient on the gross face area of a thin perforated plate."""
    s = open_share
    return 0.0 if s >= 1 else (0.707 * (1 - s) ** 0.375 + 1 - s) ** 2 / s ** 2


def fan_capacity(fan):
    rated = fan["pq"][-1][0] if "pq" in fan else fan["flow"]
    return rated * fan.get("speed", 1) * fan.get("count", 1)


def fan_flow(fan, back_pressure):
    """Total forward flow in m3/s. Each parallel fan sees the same pressure and its own series losses."""
    if not any(key in fan for key in ("pq", "speed", "count", "losses")):
        free, top = fan["flow"] / 3600, max(fan["pressure"], 1e-9)
        return free * min(1.5, max(0.0, 1 - back_pressure / top))
    speed, count = fan.get("speed", 1), fan.get("count", 1)
    if speed == 0 or count == 0:
        return 0.0
    curve = fan["pq"] if "pq" in fan else [(0, fan["pressure"]), (fan["flow"], 0)]
    # Work in rated m3/h. Both the fan pressure and the installed losses scale with speed squared.
    back = back_pressure / speed ** 2
    resistance = sum(loss["k"] * RHO / (2 * (3600 * loss["area"] * 1e-6) ** 2) for loss in fan.get("losses", ()))
    if back >= curve[0][1] or curve[-1][0] == 0:
        return 0.0
    for (q0, p0), (q1, p1) in zip(curve, curve[1:]):
        if p1 - resistance * q1 ** 2 <= back or q1 == curve[-1][0]:
            # On this segment solve R*dq² + slope*dq = head, with dq measured from q0.
            head = p0 - resistance * q0 ** 2 - back
            slope = (p0 - p1) / (q1 - q0) + 2 * resistance * q0
            divisor = slope + math.sqrt(slope ** 2 + 4 * resistance * head)
            # Continue the last falling segment for an assisting pressure beyond the rated free flow.
            q = q0 + 2 * head / divisor if divisor else q1
            if "pq" not in fan:
                q = min(q, 1.5 * curve[-1][0])
            return q * speed * count / 3600
    raise ValueError("A fan curve needs at least two points")


def balance(openings, fans, heads=None):
    """Reference pressure in Pa and signed inward flows in m3/s. Heads are local buoyancy pressures in Pa."""
    offsets = list(map(float, heads)) if heads is not None else [0.] * (len(openings) + len(fans))

    def flows(p):
        passive = []
        for o, head in zip(openings, offsets):
            local = p + head
            q = o["area"] * 1e-6 * math.sqrt(2 * abs(local) / (RHO * o.get("k", K_SHARP)))
            passive.append(-math.copysign(q, local))
        forced = []
        for f, head in zip(fans, offsets[len(openings):]):
            sign = -1 if f.get("out", True) else 1
            forced.append(sign * fan_flow(f, sign * (p + head)))
        return passive, forced

    lo, hi = -1e4, 1e4
    if heads is not None:
        passive, forced = flows(0.0)
        if sum(passive) + sum(forced) == 0:
            return 0.0, passive, forced
        # Outside the largest local head plus shut-off pressure, every active branch has the same sign.
        shutoff = max(((f["pq"][0][1] if "pq" in f else f["pressure"]) * f.get("speed", 1) ** 2 for f in fans),
                      default=0.)
        hi = max(1., shutoff + max(map(abs, offsets), default=0.))
        lo = -hi
    for _ in range(80):
        mid = (lo + hi) / 2
        passive, forced = flows(mid)
        if sum(passive) + sum(forced) > 0:
            lo = mid
        else:
            hi = mid
    p = (lo + hi) / 2
    return (p, *flows(p))


def _solve_energy(apply, rhs, theta, sink, watts, tolerance):
    """BiCGSTAB for the non-symmetric heat equation. Check both cell equations and external heat loss."""
    import numpy as np

    residual = rhs - apply(theta)
    target = 1e-7 * max(1., float(np.abs(rhs).max()))
    # Restart from the true residual after loss of orthogonality or a small recursive residual.
    if np.abs(residual).max() < target and abs((theta * sink).sum() - watts) <= tolerance:
        return
    for _ in range(8):
        shadow = residual.copy()
        direction = residual.copy()
        product = (residual * shadow).sum()
        for _ in range(2000):
            image = apply(direction)
            divisor = (image * shadow).sum()
            if divisor == 0:
                break
            alpha = product / divisor
            theta += alpha * direction
            residual -= alpha * image
            if np.abs(residual).max() < target:
                break
            correction = apply(residual)
            norm = (correction * correction).sum()
            if norm == 0:
                break
            omega = (correction * residual).sum() / norm
            if omega == 0:
                break
            theta += omega * residual
            residual -= omega * correction
            previous, product = product, (residual * shadow).sum()
            if product == 0 or np.abs(residual).max() < target:
                break
            direction = residual + (product / previous * alpha / omega) * (direction - omega * image)
        residual = rhs - apply(theta)
        if np.abs(residual).max() < target and abs((theta * sink).sum() - watts) <= tolerance:
            return
    raise ValueError("Temperature did not converge. Check the heat path to the outlets or walls.")


def solve(spec, cell=3.0, mixing=MIXING):
    """Solve the enclosure of an airflow() dict. Returns numbers for the page, the fields row by row from the bottom."""
    import numpy as np

    width = spec["width"] / 1000
    u0, v0, u1, v1 = (float(x) for x in spec["box"])
    nu, nv = max(8, round((u1 - u0) / cell)), max(8, round((v1 - v0) / cell))
    hu, hv = (u1 - u0) / nu / 1000, (v1 - v0) / nv / 1000
    openings, fans, blocks = list(spec.get("openings", [])), list(spec.get("fans", [])), [dict(b) for b in spec.get("blocks", [])]
    for item in openings + fans:
        assert item["side"] in SIDES, f"{item['name']}: the side must be one of {SIDES}"
    ports = [dict(o, kind="opening") for o in openings] + [dict(f, kind="fan") for f in fans]
    buoyancy = spec.get("buoyancy", False)
    modern = (buoyancy or "walls" in spec or spec.get("area_weighted_around", False)
              or any(key in f for f in fans for key in ("pq", "count", "speed", "losses")))
    room = float(spec.get("room", 25))
    watts = sum(b.get("watts", 0) for b in blocks)

    def cover(lo, hi, origin, step, n):
        """The share of each of n cells along one axis that lies between lo and hi."""
        edges = origin + step * np.arange(n + 1)
        return np.clip((np.minimum(edges[1:], hi) - np.maximum(edges[:-1], lo)) / step, 0, 1)

    # Open share of the width in every cell. Index [j, i]: j up, i to the back.
    blocked = np.zeros((nv, nu))
    for b in blocks:
        bu0, bv0, bu1, bv1 = b["box"]
        b["_cu"], b["_cv"] = cover(bu0, bu1, u0, hu * 1000, nu), cover(bv0, bv1, v0, hv * 1000, nv)
        blocked += b.get("fill", 1.0) * np.outer(b["_cv"], b["_cu"])
    eps = np.clip(1 - blocked, 0, 1)
    eps[eps < 0.05] = 0        # A slit of a few percent of the width carries no air worth following.
    fluid = eps > 0

    def ring(b, side=None):
        """The one-cell layer of air around a block, or on one of its sides, as the open share of each cell."""
        iu, iv = np.nonzero(b["_cu"] > 0.5)[0], np.nonzero(b["_cv"] > 0.5)[0]
        mask = np.zeros((nv, nu), bool)
        if not len(iu) or not len(iv):
            return mask
        i0, i1, j0, j1 = iu[0], iu[-1], iv[0], iv[-1]
        if side in (None, "front") and i0 > 0:
            mask[j0:j1 + 1, i0 - 1] = True
        if side in (None, "back") and i1 < nu - 1:
            mask[j0:j1 + 1, i1 + 1] = True
        if side in (None, "bottom") and j0 > 0:
            mask[j0 - 1, i0:i1 + 1] = True
        if side in (None, "top") and j1 < nv - 1:
            mask[j1 + 1, i0:i1 + 1] = True
        return mask * eps

    def edge(port):
        """Weights of the boundary cells of an opening, summing to one."""
        a, b = port["span"]
        mask = np.zeros((nv, nu))
        if port["side"] in ("front", "back"):
            mask[:, 0 if port["side"] == "front" else nu - 1] = cover(a, b, v0, hv * 1000, nv)
        else:
            mask[0 if port["side"] == "bottom" else nv - 1, :] = cover(a, b, u0, hu * 1000, nu)
        mask *= eps
        assert mask.sum() > 0, f"{port['name']}: the opening lies on a wall that is closed there"
        return mask / mask.sum()

    # Sources of volume in m3/s: the openings and fans, and the devices that move their own air.
    for port in ports:
        port["_w"] = edge(port)
    for b in blocks:
        through = b.get("through")
        if through:
            q = through["flow"] / 3600
            sink, out = ring(b, through["inlet"]), ring(b, through["outlet"])
            assert sink.sum() and out.sum(), f"{b['name']}: no air on its inlet or outlet side"
            b["_in"], b["_out"], b["_q"] = sink / sink.sum(), out / out.sum(), q

    # Flow without inertia: the flow through a face is its open share times the difference of a potential.
    gu = np.minimum(eps[:, :-1], eps[:, 1:]) * width * hv / hu      # Faces between i and i + 1.
    gv = np.minimum(eps[:-1, :], eps[1:, :]) * width * hu / hv      # Faces between j and j + 1.

    def apply(phi):
        out = np.zeros_like(phi)
        du, dv = gu * (phi[:, :-1] - phi[:, 1:]), gv * (phi[:-1, :] - phi[1:, :])
        out[:, :-1] += du
        out[:, 1:] -= du
        out[:-1, :] += dv
        out[1:, :] -= dv
        return out

    diag = np.zeros((nv, nu))
    diag[:, :-1] += gu
    diag[:, 1:] += gu
    diag[:-1, :] += gv
    diag[1:, :] += gv
    live = diag > 0
    inv = np.where(live, 1 / np.where(live, diag, 1), 0)
    phi = np.zeros_like(eps)

    def face_flows(source):
        assert abs(source[~live].sum()) < 1e-12, "an opening has no way into the enclosure"
        rhs = np.where(live, source, 0)
        if live.any():
            rhs[live] -= rhs[live].mean()              # The flows in and out balance, up to rounding.
        r = rhs - apply(phi) if phi.any() else rhs.copy()
        z = inv * r
        d, rz, target = z.copy(), float((r * z).sum()), (1e-8 if modern else 1e-11) * float(np.abs(rhs).max() or 1)
        for _ in range(20000):
            if float(np.abs(r).max()) < target:
                break
            ad = apply(d)
            alpha = rz / float((d * ad).sum())
            phi[:] += alpha * d
            r -= alpha * ad
            z = inv * r
            rz, old = float((r * z).sum()), rz
            d = z + rz / old * d
        return gu * (phi[:, :-1] - phi[:, 1:]), gv * (phi[:-1, :] - phi[1:, :])

    # Temperature above the room. Each cell takes the air that flows in, mixes a little with its neighbours and
    # adds the heat released in it. A device that moves its own air puts its heat into its outlet.
    heat = np.zeros((nv, nu))
    for b in blocks:
        if b.get("watts") and not b.get("through"):
            cells = np.maximum(ring(b), (np.outer(b["_cv"], b["_cu"]) > 0.5) * eps)
            assert cells.sum(), f"{b['name']}: no air around it to take its heat"
            heat += b["watts"] / (RHO * CP) * cells / cells.sum()
    # Conductance in W/K. The holes in a boundary do not conduct heat through acrylic.
    walls = spec.get("walls", {})
    wall_area = np.zeros_like(eps)
    for side in walls.get("sides", ()):
        face = np.zeros_like(eps)
        if side in ("front", "back"):
            face[:, 0 if side == "front" else -1] = eps[:, 0 if side == "front" else -1] * width * hv
        else:
            face[0 if side == "bottom" else -1] = eps[0 if side == "bottom" else -1] * width * hu
        for port in ports:
            if port["side"] == side:
                face -= port.get("area", 0) * 1e-6 * port["_w"]
        wall_area += np.maximum(face, 0)
    if walls.get("width_sides"):
        wall_area += 2 * hu * hv * fluid
    ua = wall_area * walls.get("u", 0)
    tolerance = max(0.05, 0.005 * watts)
    mu, mv = mixing * gu, mixing * gv
    devices = [b for b in blocks if b.get("through")]
    theta = np.zeros_like(eps)

    def temperatures(fu, fv):
        in_w, in_e = np.maximum(fu, 0) + mu, np.maximum(-fu, 0) + mu
        in_s, in_n = np.maximum(fv, 0) + mv, np.maximum(-fv, 0) + mv
        room_in = sum(max(port["q"], 0) * port["_w"] for port in ports)
        exhaust = sum(max(-port["q"], 0) * port["_w"] for port in ports)
        sink = exhaust * (RHO * CP) + ua
        if watts > 0 and not (ua.any() or (np.any(room_in) and np.any(exhaust))):
            raise ValueError("Heated enclosure has no air outlet or wall heat loss")
        # Keep the original addition order for legacy temperature fields.
        total = np.zeros_like(eps)
        total[:, 1:] += in_w
        total[:, :-1] += in_e
        total[1:] += in_s
        total[:-1] += in_n
        total += room_in
        total += ua / (RHO * CP)
        for b in devices:
            total += b["_q"] * b["_out"]
        safe = np.where(total > 0, total, 1)

        def gain(t, released):
            g = released.copy()
            g[:, 1:] += in_w * t[:, :-1]
            g[:, :-1] += in_e * t[:, 1:]
            g[1:] += in_s * t[:-1]
            g[:-1] += in_n * t[1:]
            return g

        if modern:
            # The diagonal-scaled upwind energy equation. A through device moves intake enthalpy
            # to its outlet and adds its watts exactly once on the right hand side.
            rhs = heat.copy()
            for b in devices:
                rhs += b.get("watts", 0) / (RHO * CP) * b["_out"]
            rhs /= safe
            zero = np.zeros_like(rhs)

            def apply_energy(t):
                g = gain(t, zero)
                for b in devices:
                    g += (b["_q"] * (t * b["_in"]).sum()) * b["_out"]
                return t - g / safe

            _solve_energy(apply_energy, rhs, theta, sink, watts, tolerance)
            for b in devices:
                b["_tin"] = float((theta * b["_in"]).sum())
                b["_tout"] = b["_tin"] + b.get("watts", 0) / (RHO * CP * b["_q"])
        else:
            for step in range(60000):
                g = gain(theta, heat)
                for b in devices:
                    b["_tin"] = float((theta * b["_in"]).sum())
                    b["_tout"] = b["_tin"] + b.get("watts", 0) / (RHO * CP * b["_q"])
                    g += b["_q"] * b["_out"] * b["_tout"]
                new = np.where(total > 0, g / safe, 0)
                change = float(np.abs(new - theta).max())
                theta[:] = new
                if step % 50 == 0 and change < 1e-5 and abs((theta * sink).sum() - watts) <= tolerance:
                    break
            else:
                raise ValueError("Temperature did not converge. Check the heat path to the outlets or walls.")

    def height(port):
        if port["side"] in ("front", "back"):
            return sum(port["span"]) / 2
        return v0 if port["side"] == "bottom" else v1

    heights = np.array([height(port) for port in ports])
    fan_count = sum(f.get("count", 1) for f in fans)
    reference = sum(height(f) * f.get("count", 1) for f in fans) / fan_count if fan_count else (v0 + v1) / 2
    dz = (heights - reference) / 1000
    absolute = room + 273.15

    def stack_heads(rise):
        return RHO * 9.80665 * dz * rise / (absolute + rise)

    heads = np.zeros(len(ports)) if modern else None
    if buoyancy and watts and ports:
        # A uniform warm column starts natural flow even when all fans are stopped.
        # Estimate its rise from W/(UA + rho*cp*Q). For natural flow Q itself varies with the rise.
        def bulk_conductance(rise):
            _, passive, forced = balance(openings, fans, stack_heads(rise))
            flows = passive + forced
            exchange = min(sum(max(q, 0) for q in flows), -sum(min(q, 0) for q in flows))
            return RHO * CP * exchange + ua.sum()

        conductance = bulk_conductance(0.)
        if conductance > 0:
            initial_rise = watts / conductance
        else:
            if bulk_conductance(1.) == 0:
                raise ValueError("Heated enclosure has no air outlet or wall heat loss")
            lower, upper = 0., 1.
            while upper * bulk_conductance(upper) < watts:
                upper *= 2
            for _ in range(16):
                mid = (lower + upper) / 2
                if mid * bulk_conductance(mid) < watts:
                    lower = mid
                else:
                    upper = mid
            initial_rise = (lower + upper) / 2
        heads = stack_heads(initial_rise)

    for _ in range(20):
        p, passive, forced = balance(openings, fans, heads)
        source = np.zeros_like(eps)
        flows = passive + forced
        for port, q in zip(ports, flows):
            port["q"] = q
            source += q * port["_w"]
        for b in devices:
            source += b["_q"] * (b["_out"] - b["_in"])
        fu, fv = face_flows(source)
        temperatures(fu, fv)
        if not buoyancy or not watts or not ports:
            break
        # Integrate the open-area-weighted temperature profile between the reference height and each port.
        row_area = eps.sum(axis=1)
        profile = (theta * eps).sum(axis=1) / np.where(row_area > 0, row_area, 1)
        rows = np.arange(nv)
        profile = np.interp(rows, rows[row_area > 0], profile[row_area > 0])
        edges = np.linspace(v0, v1, nv + 1)
        integral = np.r_[0., np.cumsum(profile) * hv]
        column = np.interp(heights, edges, integral) - np.interp(reference, edges, integral)
        target = stack_heads(column / np.where(dz != 0, dz, 1))
        _, passive, forced = balance(openings, fans, target)
        predicted = np.array(passive + forced)
        if np.all(np.abs(predicted - flows) <= 0.01 * np.maximum(np.abs(predicted), 1e-12)):
            break
        heads = 0.15 * heads + 0.85 * target
    else:
        raise ValueError("Buoyancy and port flows did not converge within 1%")

    # Speed of the air in the open part of each cell, at the cell centers.
    cu, cv = np.zeros((nv, nu)), np.zeros((nv, nu))
    cu[:, :-1] += fu / 2
    cu[:, 1:] += fu / 2
    cv[:-1, :] += fv / 2
    cv[1:, :] += fv / 2
    for port in ports:                                      # The boundary faces carry the opening's own flow.
        sign = {"front": 1, "back": -1, "bottom": 1, "top": -1}[port["side"]]
        (cu if port["side"] in ("front", "back") else cv)[...] += sign * port["q"] * port["_w"] / 2
    open_area = np.where(fluid, eps, 1) * width
    vel_u, vel_v = cu / (open_area * hv), cv / (open_area * hu)

    flow_in = sum(max(port["q"], 0) for port in ports)
    flow_out = -sum(min(port["q"], 0) for port in ports)
    carried = sum(-port["q"] * float((theta * port["_w"]).sum()) for port in ports if port["q"] < 0) * RHO * CP
    wall_heat = float((theta * ua).sum())
    free = sum(fan_capacity(f) for f in fans) / 3600
    volume = float(eps.sum()) * hu * hv * width

    def port_row(port):
        t = float((theta * port["_w"]).sum()) if port["q"] < 0 else 0.0
        row = {"name": port["name"], "kind": port["kind"], "side": port["side"], "span": list(port["span"]),
                "m3h": round(port["q"] * 3600, 2), "share": round(abs(port["q"]) / max(flow_in, 1e-12), 4),
                "speed": round(abs(port["q"]) / (port["area"] * 1e-6), 2) if port.get("area") else None,
                "area": port.get("area"), "rise": round(t, 2)}

        if port["kind"] == "fan" and port.get("losses"):
            one = abs(port["q"]) / max(port.get("count", 1), 1)
            row["losses_pa"] = {loss["name"]: round(loss["k"] * RHO / 2 * (one / (loss["area"] * 1e-6)) ** 2, 4)
                                for loss in port["losses"]}
        return row

    def block_row(b):
        if modern:
            # Exposed strip area = open width times contact length. The common width cancels in the mean.
            weights = (ring(b, "front") + ring(b, "back")) * (hv * b["_cv"][:, None])
            weights += (ring(b, "bottom") + ring(b, "top")) * (hu * b["_cu"])
            mean = float((theta * weights).sum() / weights.sum()) if weights.any() else None
        else:
            around = ring(b) > 0
            mean = float(theta[around].mean()) if around.any() else None
        row = {"name": b["name"], "box": [float(x) for x in b["box"]], "fill": b.get("fill", 1.0),
               "watts": b.get("watts", 0), "color": b.get("color"), "label": bool(b.get("watts") or b.get("label")),
               "around": round(mean, 2) if mean is not None else None}
        if b.get("through"):
            row.update(through=dict(b["through"]), intake=round(b["_tin"], 2), exhaust=round(b["_tout"], 2))
        return row

    result = {
        "axes": list(spec.get("axes", ("depth", "height"))), "box": [u0, v0, u1, v1], "width": spec["width"],
        "nu": nu, "nv": nv, "room": room,
        "pressure": round(p, 3), "flow_m3h": round(flow_in * 3600, 2), "free_m3h": round(free * 3600, 2),
        "watts": watts, "rise": round((carried if walls else watts) / (RHO * CP * flow_in), 2) if flow_in > 0 else None,
        "changes_per_min": round(flow_in / volume * 60, 1) if volume > 0 else None,
        "air_heat_w": round(carried, 4), "wall_heat_w": round(wall_heat, 4),
        "checks": {"in_m3h": round(flow_in * 3600, 3), "out_m3h": round(flow_out * 3600, 3),
                   "heat_out_w": round(carried + wall_heat, 2), "heat_in_w": round(watts, 2)},
        "ports": [port_row(port) for port in ports],
        "blocks": [block_row(b) for b in blocks],
        "max_rise": round(float(theta[fluid].max()), 2) if fluid.any() else 0,
        "max_speed": round(float(np.hypot(vel_u, vel_v)[fluid].max()), 3) if fluid.any() else 0,
        # The top of the speed scale: a few cells in narrow slits are much faster than the rest.
        "scale_speed": round(float(np.percentile(np.hypot(vel_u, vel_v)[fluid], 99)), 3) if fluid.any() else 0,
        "eps": [round(float(x), 3) for x in eps.ravel()],
        "vu": [round(float(x), 4) for x in vel_u.ravel()],
        "vv": [round(float(x), 4) for x in vel_v.ravel()],
        "theta": [round(float(x), 3) for x in theta.ravel()],
        "notes": list(spec.get("notes", [])),
    }
    if "bands" in spec:
        result["bands"] = []
        for band in spec["bands"]:
            scale, overrides = band.get("openings_k_scale", 1), band.get("fans", {})
            varied_openings = []
            for o in openings:
                # A slot can vary only its entrance loss and keep the friction term fixed.
                k = o.get("k", K_SHARP)
                varied_openings.append(dict(o, k=k + (scale - 1) * o.get("band_entrance_k", k)))
            varied_fans = [dict(f, losses=[dict(loss, k=overrides.get(loss["name"], loss["k"]))
                                           for loss in f["losses"]]) if "losses" in f else f for f in fans]
            bp, po, pf = balance(varied_openings, varied_fans, heads)
            flow = sum(max(q, 0) for q in po + pf)
            result["bands"].append(dict(name=band["name"], flow_m3h=round(flow * 3600, 2), pressure=round(bp, 3)))
    return result
