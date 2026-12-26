// Browser port of mixer_sleeve.py on manifold-3d. Each function mirrors the one of the same
// name in the .py; the constants (P) are translated from the .py by export_web.py.
// The floor fillets are added strips that follow the walls and the end stop. ROUND comes from a
// rounded outer box and one pf.roundEdge per edge that round_edges() rounds in smlibpy.
function pfModel(P, pf) {
  const { Manifold, CrossSection } = pf;
  const U = (l) => Manifold.union(l.filter(Boolean));
  const box = (x0, y0, z0, x1, y1, z1) => Manifold.cube([x1 - x0, y1 - y0, z1 - z0]).translate(x0, y0, z0);

  function hole_points() {
    const cx = P.TOTAL_LEN / 2, cy = P.OUT_D / 2, [px, py] = P.HOLE_PATTERN;
    return [-1, 1].flatMap((sx) => [-1, 1].map((sy) => [cx + (sx * px) / 2, cy + (sy * py) / 2]));
  }
  function gusset_points(lip_end) {
    const pts = [];
    for (let x = P.GUSSET_FIRST; P.GUSSETS && x + P.GUSSET_T / 2 <= lip_end; x += P.GUSSET_PITCH) pts.push(x);
    return pts;
  }
  function hex_grid(x0, x1, v0, v1, keep = [], size = P.VENT_HEX) {
    const flat = (size * Math.sqrt(3)) / 2, p = flat + P.VENT_WEB, dx = (p * Math.sqrt(3)) / 2, pts = [];
    for (let i = 0; x0 + size / 2 + i * dx + size / 2 <= x1; i++) {
      const x = x0 + size / 2 + i * dx;
      for (let j = 0; ; j++) {
        const v = v0 + flat / 2 + j * p + (i % 2 ? p / 2 : 0);
        if (v + flat / 2 > v1) break;
        if (keep.every(([kx, kv, kr]) => Math.hypot(x - kx, v - kv) > kr + size / 2)) pts.push([x, v]);
      }
    }
    return pts;
  }
  // Hexes at 2D points, a corner on +X (up: a corner on +Y, which becomes Z on a side plane).
  const hexes = (pts, size, up = false) => CrossSection.union(pts.map(([a, b]) =>
    CrossSection.circle(size / 2, 6).rotate(up ? 90 : 0).translate([a, b])));

  function vents() {
    const m = P.VENT_MARGIN, keep = hole_points().map(([x, y]) => [x, y, P.PAD_R]), cut = [];
    const back = hex_grid(m, P.LEN - m, P.WALL + P.FILLET + m, P.OUT_D - P.WALL - P.FILLET - m, keep);
    if (back.length) cut.push(Manifold.extrude(hexes(back, P.VENT_HEX), P.BASE + 2).translate(0, 0, -1));
    // Side and end vents stay between the floor fillet and the lip fill, points along Z.
    const zs = [P.BASE + P.FILLET + P.SIDE_MARGIN, P.BASE + P.IN_H - P.LIP - P.SIDE_MARGIN];
    const side = P.SIDE_VENTS ? hex_grid(zs[0], zs[1], m, P.LEN - m, [], P.SIDE_HEX) : [];
    if (side.length) {
      const cs = hexes(side.map(([z, x]) => [x, z]), P.SIDE_HEX, true);
      for (const y of [P.WALL / 2, P.OUT_D - P.WALL / 2]) cut.push(pf.xz(cs, P.WALL + 2, y - P.WALL / 2 - 1));
    }
    const ys = [P.WALL + P.END_CORNER_R + m, P.OUT_D - P.WALL - P.END_CORNER_R - m];
    const end = P.END_VENTS ? hex_grid(zs[0], Math.min(zs[1], P.END_H - P.SIDE_MARGIN), ys[0], ys[1], [], P.SIDE_HEX) : [];
    if (end.length) cut.push(pf.yz(hexes(end.map(([z, y]) => [y, z]), P.SIDE_HEX, true), P.END + 2, P.LEN - 1));
    return U(cut);
  }

  function check_design() {
    const c = pf.check;
    c(P.IN_H >= P.MIX_H + P.CLEAR_TOP, "the wall is too low for the mixer");
    c(P.LIP - P.FILL <= P.LIP_FILL_SLACK,
      `the fill under the lips would be ${(P.LIP - P.FILL).toFixed(1)} mm shallower than the lip and too steep to print: ` +
      `raise WALL_H to at least ${(P.BASE + P.MIX_H + P.CLEAR_TOP + P.LIP - P.LIP_FILL_SLACK + P.LIP_T).toFixed(1)}, lower LIP to ` +
      `${(P.FILL + P.LIP_FILL_SLACK).toFixed(1)}, or raise LIP_FILL_SLACK`);
    c(P.END_CORNER_R <= P.MIX_CORNER_R + P.CLEAR, "the stop's corners are rounder than the mixer's, so it cannot seat");
    c(P.LIP_FREE >= P.LEN - P.CLEAR - P.MIX_D + P.MIX_REAR_D, "the side lips would hit the raised jack section");
    if (P.END_LIP_W > 0) {
      c(P.MIX_LEAN > 0, "MIX_LEAN is zero, so the end lip has no slope to hold");
      c(P.MIX_LEAN <= P.MIX_H - P.MIX_NOSE_H, "the end lip would lean more than 45 degrees and need supports");
      c(P.END_TOP - P.LIP_TIP_Z >= 6 * P.LAYER,
        `the tip of the end lip is too thin: raise END_TOP to at least ${(P.LIP_TIP_Z + 6 * P.LAYER).toFixed(1)} or lower END_LIP`);
      c(P.END_LIP <= P.MIX_KNOB_D - 8, "END_LIP leaves less than 8 mm to the first knobs");
      c(P.END_TRI <= 0 || P.END_H >= P.END_TOP || P.END_LIP_W / 2 + 2 * P.END_TRI + P.BOW + P.END_CORNER_R < P.IN_D / 2,
        "the end lip and the S curves do not fit side by side: lower END_LIP_W or END_TRI");
    }
    c(P.END_TOP <= P.OUT_H, "END_TOP must not be over WALL_H");
    c(P.LEN <= P.MIX_D + P.CLEAR, "sleeve is longer than the mixer");
    c(Math.max(P.MIX_W_BOTTOM, P.MIX_W_TOP) <= P.MIX_W, "MIX_W must be the widest point of the body");
    c(P.MIX_W_AT > 0 && P.MIX_W_AT < P.LEN, "MIX_W_AT must lie inside the sleeve");
  }

  // smlibpy's Spline through three points, as a quadratic in chord length (within 0.01 mm here).
  function spline(p0, p1, p2, n = 48) {
    const d1 = Math.hypot(p1[0] - p0[0], p1[1] - p0[1]), d2 = Math.hypot(p2[0] - p1[0], p2[1] - p1[1]);
    const t1 = d1 / (d1 + d2), ts = [0, t1, 1], ps = [p0, p1, p2];
    return Array.from({ length: n + 1 }, (_, i) => {
      const t = i / n, out = [0, 0];
      for (let a = 0; a < 3; a++) {
        let l = 1;
        for (let b = 0; b < 3; b++) if (b !== a) l *= (t - ts[b]) / (ts[a] - ts[b]);
        out[0] += l * ps[a][0]; out[1] += l * ps[a][1];
      }
      return out;
    });
  }
  const line = (p, q, n = 24) => Array.from({ length: n + 1 }, (_, i) => [p[0] + ((q[0] - p[0]) * i) / n, p[1] + ((q[1] - p[1]) * i) / n]);

  // The extra lip reach at x: LIP_BULGE in the middle of the lip, none at its ends and outside.
  function bulge(x) {
    const t = (x - P.LIP_FREE) / (P.LIP_END - P.LIP_FREE);
    return t > 0 && t < 1 ? P.LIP_BULGE * Math.sin(Math.PI * t) : 0;
  }
  function outline_edges(extra, x_open = -1, x_bottom = P.LEN - P.CLEAR, bulged = false) {
    const yc = P.WALL + P.IN_D / 2, x_wide = x_bottom - P.MIX_W_AT;
    const hb = P.MIX_W_BOTTOM / 2 + extra, hw = P.MIX_W / 2 + extra, ht = P.MIX_W_TOP / 2 + extra;
    const side = (pts, s) => (bulged ? pts.map(([x, y]) => [x, y + s * bulge(x)]) : pts);
    return [side(spline([x_open, yc - ht], [x_wide, yc - hw], [x_bottom, yc - hb]), 1),
      line([x_bottom, yc - hb], [x_bottom, yc + hb]),
      side(spline([x_bottom, yc + hb], [x_wide, yc + hw], [x_open, yc + ht]), -1),
      line([x_open, yc + ht], [x_open, yc - ht])];
  }
  const loop2 = (edges) => edges.flatMap((e) => e.slice(0, -1));
  // With r, the two corners at the bottom edge get that radius: shrinking and growing the outline
  // rounds all four corners, and the open end then gets its square corners back.
  function outline(extra, r = 0, x_open = -1, x_bottom = P.LEN - P.CLEAR, bulged = false) {
    const cs = pf.poly(loop2(outline_edges(extra, x_open, x_bottom, bulged)));
    if (!(r > 0)) return cs;
    const open = CrossSection.square([x_bottom - 1.5 * r - x_open + 2, P.OUT_D + 2]).translate([x_open - 2, -1]);
    return cs.offset(-r, "Round", 2, 96).offset(r, "Round", 2, 96).add(cs.intersect(open));
  }
  // The y of a spline side at x, from a dense sample.
  function sideY(pts) {
    const s = pts.slice().sort((a, b) => a[0] - b[0]);
    return (x) => {
      if (x <= s[0][0]) return s[0][1];
      for (let i = 1; i < s.length; i++)
        if (x <= s[i][0]) { const t = (x - s[i - 1][0]) / (s[i][0] - s[i - 1][0]); return s[i - 1][1] + t * (s[i][1] - s[i - 1][1]); }
      return s[s.length - 1][1];
    };
  }

  // A concave fillet of radius R between a wall at y = 0 (material at y < 0) and the floor at z = zf,
  // as the 2D (y, z) region to add.
  function filletYZ(R, zf, n = 48) {
    const pts = [[-0.05, zf - 0.05], [R, zf - 0.05]];
    for (let i = 0; i <= n; i++) {
      const a = (Math.PI * 3) / 2 - (Math.PI / 2) * (i / n);
      pts.push([R + R * Math.cos(a), zf + R + R * Math.sin(a)]);
    }
    pts.push([-0.05, zf + R]);
    return pts;
  }

  // The side view of the walls from the end of the lips on: down to END_TOP, then round the outside of
  // the stop. slope is the straight way down, or null when END_TOP is the wall height.
  const EX = P.TOTAL_LEN - P.END_ROUND, EZ = P.END_TOP - P.END_ROUND;  // Centre of the outside round.
  const slope = P.END_TOP < P.OUT_H
    ? [[P.LIP_END + P.ROUND + 0.5, P.OUT_H], [P.TOTAL_LEN - Math.max(P.END_ROUND, P.END + P.END_LIP + 1), P.END_TOP]] : null;
  const wedge = P.END_H < P.END_TOP && P.END_TRI <= 0;  // The walls go down to the stop at 45 degrees.

  function round_edges(lip_end) {
    const R = P.ROUND, y0 = P.WALL, y1 = P.WALL + P.IN_D, H = P.OUT_H, zt = P.BASE + P.IN_H, zb = zt - P.FILL;
    const e = outline_edges(P.CLEAR, -1, P.LEN), lowY = sideY(e[0]), highY = sideY(e[2]);
    const up = [0, 0, 1], down = [0, 0, -1], X = P.TOTAL_LEN, ed = [];
    const add = (A, B, n1, n2) => { if (Math.hypot(B[0] - A[0], B[1] - A[1], B[2] - A[2]) > 0.01) ed.push(pf.roundEdge(A, B, n1, n2, R)); };
    // The inner wall tops by the open end, where the lips are cut away.
    add([0, y0, H], [P.LIP_FREE, y0, H], up, [0, 1, 0]);
    add([0, y1, H], [P.LIP_FREE, y1, H], up, [0, -1, 0]);
    // Each lip end: its top edge, and the bottom edge of the fill under it.
    for (const [x, sx] of [[P.LIP_FREE, -1], [lip_end, 1]]) {
      add([x, y0, H], [x, lowY(x) + P.LIP, H], up, [sx, 0, 0]);
      add([x, highY(x) - P.LIP, H], [x, y1, H], up, [sx, 0, 0]);
      if (P.FILL > 0) {
        add([x, lowY(x), zb], [x, lowY(x) + P.LIP - P.FILL, zb], down, [sx, 0, 0]);
        add([x, highY(x) - P.LIP + P.FILL, zb], [x, highY(x), zb], down, [sx, 0, 0]);
      }
    }
    // The outer edges of the walls down to the stop and round it.
    for (const [y, sy] of [[0, -1], [P.OUT_D, 1]]) {
      if (wedge) {
        add([X, y, P.END_H], [X - (P.END_TOP - P.END_H), y, P.END_TOP], [0, sy, 0], [1, 0, 1]);
        continue;
      }
      if (slope) {
        const [[xa, za], [xb, zb2]] = slope;
        add([xa, y, za], [xb, y, zb2], [0, sy, 0], [za - zb2, 0, xb - xa]);
        add([xb, y, zb2], [EX, y, zb2], [0, sy, 0], up);
      }
      if (P.END_ROUND > R) {
        const ring = pf.poly(pf.corner(P.END_ROUND, y, 1, sy, R));       // (radius, y), turned about the Y axis.
        ed.push(Manifold.revolve(ring, 144, 90).transform([1, 0, 0, 0, 0, 0, 1, 0, 0, 1, 0, 0, EX, 0, EZ, 1]));
      }
    }
    return ed;
  }

  // The floor fillet round the two corners at the stop, when they are rounder than the fillet.
  // Sharper corners need none: the fillets along the walls and the stop meet there.
  function cornerFillets(lowY) {
    const r = P.END_CORNER_R, yc = P.WALL + P.IN_D / 2;
    if (r <= P.FILLET) return [];
    const ring = Manifold.revolve(pf.poly(filletYZ(P.FILLET, P.BASE).map(([u, z]) => [r - u, z])), 144, 90)
      .rotate(0, 0, -90).translate(P.LEN - r, lowY(P.LEN - r) + r, 0);
    return [ring, ring.mirror([0, 1, 0]).translate(0, 2 * yc, 0)];
  }

  // The end lip: up along the lean of the mixer's front, and at 45 degrees over its panel if it reaches that far.
  const ym0 = Math.max(P.WALL / 2, P.OUT_D / 2 - P.END_LIP_W / 2), ym1 = P.OUT_D - ym0;
  function end_lip() {
    const zs = P.BASE + P.MIX_NOSE_H + P.END_LIP_GAP;
    const pts = [[P.LEN, zs], ...(P.END_LIP > P.MIX_LEAN ? [[P.LEN - P.MIX_LEAN, P.LIP_Z]] : []), [P.LEN - P.END_LIP, P.LIP_TIP_Z],
      [P.LEN - P.END_LIP, P.END_TOP], [P.LEN + 0.5, P.END_TOP], [P.LEN + 0.5, zs]];
    return pf.xz(pts, ym1 - ym0, ym0);
  }
  // What TIP_ROUND cuts off the tip: a round that touches its end face and the outside of the stop.
  function tip_round(lowY) {
    const r = P.TIP_ROUND, xt = P.LEN - P.END_LIP, x = xt + r, E = P.END_ROUND, top = P.OUT_H + 1;
    const flat = x <= EX, z = flat ? P.END_TOP - r : EZ + Math.sqrt((E - r) ** 2 - (x - EX) ** 2);
    const a1 = flat ? Math.PI / 2 : Math.atan2(z - EZ, x - EX), n = 24, e = 0.02;
    const pts = [[xt - e, top], [xt - e, z]];
    for (let i = 0; i <= n; i++) {
      const a = Math.PI + ((a1 - Math.PI) * i) / n;
      pts.push([x + r * Math.cos(a), z + r * Math.sin(a)]);
    }
    const q = [x + (r + e) * Math.cos(a1), z + (r + e) * Math.sin(a1)];
    pts.push(q, [q[0], top]);
    const y = Math.max(ym0, lowY(xt));
    return pf.xz(pts, P.OUT_D - 2 * y, y);
  }

  function build() {
    check_design();
    const y0 = P.WALL, y1 = P.WALL + P.IN_D, zf = P.BASE, zt = P.BASE + P.IN_H, R = P.ROUND;
    // The outer box, with ROUND on all its edges.
    let part = R > 0
      ? Manifold.hull([0, 1].flatMap((i) => [0, 1].flatMap((j) => [0, 1].map((k) =>
        pf.sphere(R, 64).translate(i ? P.TOTAL_LEN - R : R, j ? P.OUT_D - R : R, k ? P.OUT_H - R : R)))))
      : box(0, 0, 0, P.TOTAL_LEN, P.OUT_D, P.OUT_H);
    const cuts = [
      Manifold.extrude(outline(P.CLEAR, P.END_CORNER_R, -1, P.LEN), zt - zf).translate(0, 0, zf),
      Manifold.extrude(outline(P.CLEAR - P.LIP, P.END_CORNER_R, -1, P.LEN, true), P.OUT_H - zt + 2).translate(0, 0, zt - 1)];
    // The lips stop before the end stop, where the cavity goes on up.
    const lip_end = P.LIP_END;
    cuts.push(box(-1, y0, zt, P.LIP_FREE, y1, P.OUT_H + 1),
      Manifold.extrude(outline(P.CLEAR, P.END_CORNER_R, -1, P.LEN), P.OUT_H - zt + 2).translate(0, 0, zt - 1)
        .intersect(box(lip_end, -1, zt - 1, P.LEN + 1, P.OUT_D + 1, P.OUT_H + 1)));
    part = part.subtract(U(cuts));

    if (P.FILL > 0) {
      // The slab goes 0.05 mm into the wall, so no hairline gap stays between them.
      const slab = Manifold.extrude(outline(P.CLEAR + 0.05, 0, -1, P.LEN), P.FILL).translate(0, 0, zt - P.FILL);
      const z3 = (z) => ([x, y]) => [x, y, z];
      const core = pf.loft(loop2(outline_edges(P.CLEAR - P.LIP + P.FILL, -1, P.LEN, true)).map(z3(zt - P.FILL)),
        loop2(outline_edges(P.CLEAR - P.LIP, -1, P.LEN, true)).map(z3(zt)));
      // The core and the slab end at the same height, so clear the opening there: a film would stay.
      const film = Manifold.extrude(outline(P.CLEAR - P.LIP, 0, -1, P.LEN, true), 1).translate(0, 0, zt - 0.01);
      part = part.add(slab.subtract(core).subtract(film).intersect(box(P.LIP_FREE, -1, zt - P.FILL - 1, lip_end, P.OUT_D + 1, zt + 1)));
    }

    const top = P.OUT_H + 10, X = P.TOTAL_LEN, e = outline_edges(P.CLEAR, -1, P.LEN);
    if (slope) part = part.subtract(pf.xz([...slope, [X + 1, P.END_TOP], [X + 1, top], [slope[0][0], top]], P.OUT_D + 2, -1));
    if (wedge) {
      part = part.subtract(pf.xz([[X + 1, P.END_H - 1], [X + 1, top], [X - (top - P.END_H), top]], P.OUT_D + 2, -1));
      if (P.END_LIP_W > 0) part = part.add(box(P.LEN, ym0, P.END_H - 1, X, ym1, P.END_TOP));
    } else if (P.END_H < P.END_TOP) {
      // The stop dips to END_H between the walls and the end lip, down and up along S curves.
      const ya = y0 + P.BOW + P.END_CORNER_R, yb = y1 - P.BOW - P.END_CORNER_R, n = 32;
      const s = Array.from({ length: n + 1 }, (_, i) => [(P.END_TRI * i) / n, P.END_TOP - ((P.END_TOP - P.END_H) * (1 - Math.cos((Math.PI * i) / n))) / 2]);
      for (const [a, b] of P.END_LIP_W > 0 ? [[ya, ym0], [ym1, yb]] : [[ya, yb]]) {
        const prof = [[a, top], ...s.map(([u, z]) => [a + u, z]), ...s.slice().reverse().map(([u, z]) => [b - u, z]), [b, top]];
        part = part.subtract(pf.yz(prof, P.END + 2, P.LEN - 1));
      }
    }
    if (P.END_LIP_W > 0) part = part.add(end_lip());
    if (P.END_ROUND > 0) part = part.subtract(box(EX, -1, EZ, X + 1, P.OUT_D + 1, P.OUT_H + 1)
      .subtract(pf.xz(CrossSection.circle(P.END_ROUND, 288).translate([EX, EZ]), P.OUT_D + 4, -2)));
    if (P.END_LIP_W > 0 && P.TIP_ROUND > 0) part = part.subtract(tip_round(sideY(e[0])));

    // ROUND on the edges round_edges() picks after the outer box: the inner wall tops by the open
    // end, the lip ends, and the outer edges of the walls down to the stop and round it.
    if (R > 0) part = part.subtract(U(round_edges(lip_end)));

    // Floor fillets along both walls, bent to follow them, and the same fillet along the end stop.
    const lowY = sideY(e[0]), highY = sideY(e[2]);
    const strip = pf.yz(filletYZ(P.FILLET, zf), P.LEN, 0).refineToLength(4);
    const lowF = strip.warp((v) => { v[1] += lowY(v[0]); });
    const highF = strip.mirror([0, 1, 0]).warp((v) => { v[1] += highY(v[0]); });
    const endF = pf.xz(filletYZ(P.FILLET, zf).map(([u, z]) => [P.LEN - u, z]), P.IN_D, y0);
    part = U([part, lowF, highF, endF, ...cornerFillets(lowY)]);
    // Drop slivers of no volume that a cutter can leave where it ends on an open edge.
    part = Manifold.compose(part.decompose().filter((c) => c.volume() > 0.01));

    const marks = hole_points().map(([x, y]) => pf.cyl(P.MARK_D / 2, P.MARK_DEPTH + 1, -1, 32).translate(x, y, 0));
    part = part.subtract(U([...marks, vents()]));

    const t = 1.5, gus = [];
    for (const [y, s] of [[0, -1], [P.OUT_D, 1]]) {
      const tri = [[y + s * P.GUSSET, 0], [y - s * t, 0], [y - s * t, P.GUSSET + t]];
      for (const x of gusset_points(lip_end)) gus.push(pf.yz(tri, P.GUSSET_T, x - P.GUSSET_T / 2));
    }
    return gus.length ? U([part, ...gus]) : part;
  }

  function device() {
    const y0 = P.WALL + P.CLEAR, x1 = P.LEN - P.CLEAR, x0 = x1 - P.MIX_D, z0 = P.BASE + P.FOOT_H;
    const h = P.MIX_H - P.FOOT_H, zt = z0 + h, zn = P.BASE + P.MIX_NOSE_H, l = P.MIX_LEAN;
    let body = Manifold.extrude(outline(0, P.MIX_CORNER_R, x0), h).translate(0, 0, z0);
    // The front leans back up to the panel, which sits under the end lip.
    if (l > 0) body = body.subtract(pf.xz([[x1, zn], [x1 + 1, zn], [x1 + 1, zt + 1], [x1 - l, zt + 1], [x1 - l, zt]], P.OUT_D + 4, -2));
    // The raised jack section at the rear, with its slope.
    const d = P.MIX_REAR_H - P.MIX_H;
    if (P.MIX_REAR_D > 0 && d > 0) {
      const xr = x0 + P.MIX_REAR_D;
      body = body.add(pf.xz([[x0, zt - 1], [xr, zt - 1], [xr, zt], [xr - d, zt + d], [x0, zt + d]], P.OUT_D + 4, -2)
        .intersect(Manifold.extrude(outline(0, 0, x0), P.BASE + P.MIX_REAR_H + 1)));
    }
    const feet = [x0 + 15, x1 - 15].flatMap((fx) => [y0 + 15, y0 + P.MIX_W - 15].map((fy) =>
      pf.cyl(6, Math.max(P.FOOT_H, 0.01), P.BASE, 32).translate(fx, fy, 0)));
    return U([body, ...feet]);
  }

  // The removable top clip, a port of top_clip.py.
  // An outline of [x, z, cut, round] corners: cut is a chamfer, round a fillet, both in mm.
  function rounded(pts, n = 32) {
    return pts.flatMap(([x, z, cut = 0, r = 0], i) => {
      if (!(cut > 0) && !(r > 0)) return [[x, z]];
      const to = (q) => { const l = Math.hypot(q[0] - x, q[1] - z); return [(q[0] - x) / l, (q[1] - z) / l]; };
      const a = to(pts[(i + pts.length - 1) % pts.length]), b = to(pts[(i + 1) % pts.length]);
      if (cut > 0) return [[x + a[0] * cut, z + a[1] * cut], [x + b[0] * cut, z + b[1] * cut]];
      const half = Math.acos(a[0] * b[0] + a[1] * b[1]) / 2, m = to([x + a[0] + b[0], z + a[1] + b[1]]);
      const d = r / Math.tan(half), c = [x + (m[0] * r) / Math.sin(half), z + (m[1] * r) / Math.sin(half)];
      const a0 = Math.atan2(z + a[1] * d - c[1], x + a[0] * d - c[0]);
      let turn = Math.atan2(z + b[1] * d - c[1], x + b[0] * d - c[0]) - a0;
      turn -= 2 * Math.PI * Math.round(turn / (2 * Math.PI));
      return Array.from({ length: n + 1 }, (_, k) => [c[0] + r * Math.cos(a0 + (turn * k) / n), c[1] + r * Math.sin(a0 + (turn * k) / n)]);
    });
  }
  // The counter-clockwise outline (x, z) from y0 to y1, with a 45 degree chamfer e along both sides.
  function chamferedXZ(pts, y0, y1, e) {
    const n = pts.length;
    const inner = pts.map((p, i) => {
      const unit = (u, v) => { const l = Math.hypot(v[0] - u[0], v[1] - u[1]); return [-(v[1] - u[1]) / l, (v[0] - u[0]) / l]; };
      const a = unit(pts[(i + n - 1) % n], p), b = unit(p, pts[(i + 1) % n]), k = e / (1 + a[0] * b[0] + a[1] * b[1]);
      return [p[0] + (a[0] + b[0]) * k, p[1] + (a[1] + b[1]) * k];
    });
    const rings = e > 0 ? [[inner, y0], [pts, y0 + e], [pts, y1 - e], [inner, y1]] : [[pts, y0], [pts, y1]];
    const v = rings.flatMap(([ring, y]) => ring.flatMap(([x, z]) => [x, y, z])), t = [], last = (rings.length - 1) * n;
    for (let k = 0; k < last; k += n) for (let i = 0; i < n; i++) {
      const j = (i + 1) % n;
      t.push(k + i, k + n + j, k + j, k + i, k + n + i, k + n + j);
    }
    for (const [a, b, c] of pf.M.triangulate([rings[0][0]])) t.push(a, b, c, last + a, last + c, last + b);
    return new Manifold(new pf.M.Mesh({ numProp: 3, vertProperties: new Float32Array(v), triVerts: new Uint32Array(t) }));
  }

  function build_clip() {
    const flat = (P.VENT_HEX * Math.sqrt(3)) / 2, pitch = flat + P.VENT_WEB;
    const rowX = P.VENT_MARGIN + P.VENT_HEX / 2 + (pitch * Math.sqrt(3)) / 2;
    const rowY = P.WALL + P.FILLET + P.VENT_MARGIN + flat / 2 + pitch / 2;
    const studs = Array.from({ length: P.CLIP_HEXES }, (_, i) => [rowX, rowY + (P.CLIP_HEX_FIRST + i) * pitch]);
    const two = P.CLIP_ROWS > 1 && P.CLIP_HEXES > 1, row2X = two ? rowX + (pitch * Math.sqrt(3)) / 2 : rowX;
    const all = two ? [...studs, ...studs.slice(0, -1).map(([, y]) => [row2X, y + pitch / 2])] : studs;
    const y0 = studs[0][1] - flat / 2 - P.CLIP_SIDE, y1 = studs[studs.length - 1][1] + flat / 2 + P.CLIP_SIDE;
    const xIn = P.LEN - P.CLEAR - P.MIX_D - P.CLIP_PLAY_X, xOut = xIn - P.CLIP_ARM, xRoot = xIn - P.CLIP_ARM_ROOT;
    const zLip = P.BASE + P.MIX_REAR_H + P.CLIP_PLAY_Z, zTop = zLip + P.CLIP_LIP_T, zBack = -P.CLIP_GRIP_GAP;
    const zJaw = P.BASE + P.CLIP_GRIP_GAP, zJawTop = zJaw + P.CLIP_JAW, xTip = row2X + P.VENT_HEX / 2 + 1.5;
    const tongue = rowX - P.VENT_HEX / 2 + 0.5, zb = zBack - P.CLIP_SPRING, zr = zBack - P.CLIP_SPRING_ROOT, xLip = xIn + P.CLIP_LIP;

    const m = P.VENT_MARGIN, vents = hex_grid(m, P.LEN - m, P.WALL + P.FILLET + m, P.OUT_D - P.WALL - P.FILLET - m,
      hole_points().map(([x, y]) => [x, y, P.PAD_R]));
    pf.check(all.every(([x, y]) => vents.some(([a, b]) => Math.hypot(a - x, b - y) < 0.01)),
      "the top clip finds no vents there: change CLIP_HEX_FIRST, or set CLIP_HEXES to 0 for no clip");
    pf.check(P.CLIP_JAW + P.CLIP_GRIP_GAP <= P.FOOT_H - 0.5, "the front tongue of the top clip does not fit under the mixer: raise FOOT_H, lower CLIP_GRIP_GAP, or set CLIP_HEXES to 0 for no clip");
    pf.check(xIn < -1, "the mixer ends inside the sleeve, so the top clip cannot reach round it: lower SLEEVE_H, raise MIX_D, or set CLIP_HEXES to 0 for no clip");
    // The springy tongue is a tapered beam, held at the edge of the plate and pushed back at the studs.
    let give = 0, most = 0;
    for (let i = 0; i < 400; i++) {
      const h = P.CLIP_SPRING_ROOT + ((P.CLIP_SPRING - P.CLIP_SPRING_ROOT) * (i + 0.5)) / 400, a = tongue * (1 - (i + 0.5) / 400);
      give += (((12 * a * a) / h ** 3) * tongue) / 400;
      most = Math.max(most, (6 * a) / h ** 2);
    }
    const strain = (most * (P.CLIP_STUD_H + P.CLIP_GRIP_GAP)) / give;
    pf.check(strain < 0.015, `the springy tongue of the top clip would bend ${(100 * strain).toFixed(1)}%, over 1.5%: lower CLIP_STUD_H, or set CLIP_HEXES to 0 for no clip`);

    const outline = rounded([[xRoot, zr, 0, P.CLIP_BACK_R], [0, zr], [tongue, zb], [xTip, zb], [xTip, zBack, 0.5], [-0.3, zBack], [-0.3, zJaw],
      [P.CLIP_JAW_L, zJaw, 0.5], [P.CLIP_JAW_L, zJawTop, 0.5], [xIn, zJawTop, 0, 2], [xIn, zLip, 0, 2],
      [xLip, zLip, 0, P.CLIP_ROUND], [xLip, zTop - 0.8, 0, P.CLIP_ROUND], [xOut, zTop, 0, P.CLIP_TOP_R]]);
    let part = chamferedXZ(outline, y0, y1, P.CLIP_EDGE);

    const cuts = [], c = P.CLIP_TIP_CORNER;
    for (const [y, s] of [[y0, 1], [y1, -1]])
      for (const [x, z0, z1] of [[xTip, zr - 1, zBack + 0.1], [P.CLIP_JAW_L, zJaw - 0.1, zJawTop + 0.1], [xLip, zLip - 0.1, zTop + 1]])
        cuts.push(Manifold.extrude(pf.poly([[x - c - 1, y - s], [x + 1, y - s], [x + 1, y + s * (c + 1)]]), z1 - z0).translate(0, 0, z0));
    if (P.CLIP_MARK > 0) {
      // Hexes in the back of the arm, square to its lean.
      const lean = Math.atan2(P.CLIP_ARM_ROOT - P.CLIP_ARM, zTop - zr), co = Math.cos(lean), si = Math.sin(lean);
      const z = (zr + P.CLIP_BACK_R + zTop - P.CLIP_TOP_R) / 2, x = xRoot + (z - zr) * Math.tan(lean);
      for (const [, y] of studs)
        cuts.push(Manifold.extrude(CrossSection.circle(flat / 2, 6), P.CLIP_MARK + 2).translate(0, 0, -P.CLIP_MARK)
          .transform([0, 1, 0, 0, -si, 0, -co, 0, -co, 0, si, 0, x, y, z, 1]));
    }
    part = part.subtract(U(cuts));

    // Each stud is a hex with 45 degree sides, on a root that goes into the tongue. One hull makes both, so they join.
    const r = P.VENT_HEX / 2 - (P.CLIP_STUD_GAP * 2) / Math.sqrt(3), rt = r - (P.CLIP_STUD_H * 2) / Math.sqrt(3);
    const hex = Array.from({ length: 6 }, (_, i) => [r * Math.cos((i * Math.PI) / 3), r * Math.sin((i * Math.PI) / 3)]);
    return U([part, ...all.map(([x, y]) => Manifold.hull([[-0.5, 1], [0, 1], [P.CLIP_STUD_H, rt / r]].flatMap(([z, k]) =>
      hex.map(([u, v]) => [x + u * k, y + v * k, zBack + z]))))]);
  }

  // The sleeve prints flat on its back, as built, and the clip on its side.
  const parts = { sleeve: build() };
  if (P.CLIP_HEXES > 0) parts.top_clip = build_clip();
  return { parts, device: device(), printFlip: { top_clip: [90, 0, 0] } };
}
