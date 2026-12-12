// Browser port of mixer_sleeve.py on manifold-3d. Each function mirrors the one of the same
// name in the .py; the constants (P) are translated from the .py by export_web.py.
// The floor and end-stop fillets are added strips that follow the walls, and the outer rounds
// come from a rounded box; the 1 mm rounds on the lip ends, the open end and the slope stay sharp.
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
    const ys = [P.WALL + P.END_FILLET + m, P.OUT_D - P.WALL - P.END_FILLET - m];
    const end = hex_grid(zs[0], Math.min(zs[1], P.END_H - P.SIDE_MARGIN), ys[0], ys[1], [], P.SIDE_HEX);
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

  function outline_edges(extra, x_open = -1, x_bottom = P.LEN - P.CLEAR) {
    const yc = P.WALL + P.IN_D / 2, x_wide = x_bottom - P.MIX_W_AT;
    const hb = P.MIX_W_BOTTOM / 2 + extra, hw = P.MIX_W / 2 + extra, ht = P.MIX_W_TOP / 2 + extra;
    return [spline([x_open, yc - ht], [x_wide, yc - hw], [x_bottom, yc - hb]),
      line([x_bottom, yc - hb], [x_bottom, yc + hb]),
      spline([x_bottom, yc + hb], [x_wide, yc + hw], [x_open, yc + ht]),
      line([x_open, yc + ht], [x_open, yc - ht])];
  }
  const loop2 = (edges) => edges.flatMap((e) => e.slice(0, -1));
  const outline = (extra, x_open, x_bottom) => pf.poly(loop2(outline_edges(extra, x_open, x_bottom)));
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
  function filletYZ(R, zf, n = 16) {
    const pts = [[-0.05, zf - 0.05], [R, zf - 0.05]];
    for (let i = 0; i <= n; i++) {
      const a = (Math.PI * 3) / 2 - (Math.PI / 2) * (i / n);
      pts.push([R + R * Math.cos(a), zf + R + R * Math.sin(a)]);
    }
    pts.push([-0.05, zf + R]);
    return pts;
  }

  function build() {
    check_design();
    const y0 = P.WALL, y1 = P.WALL + P.IN_D, zf = P.BASE, zt = P.BASE + P.IN_H, R = P.ROUND;
    // The outer box, with ROUND on all its edges.
    let part = R > 0
      ? Manifold.hull([0, 1].flatMap((i) => [0, 1].flatMap((j) => [0, 1].map((k) =>
        pf.sphere(R, 24).translate(i ? P.TOTAL_LEN - R : R, j ? P.OUT_D - R : R, k ? P.OUT_H - R : R)))))
      : box(0, 0, 0, P.TOTAL_LEN, P.OUT_D, P.OUT_H);
    const cuts = [
      Manifold.extrude(outline(P.CLEAR, -1, P.LEN), zt - zf).translate(0, 0, zf),
      Manifold.extrude(outline(P.CLEAR - P.LIP, -1, P.LEN), P.OUT_H - zt + 2).translate(0, 0, zt - 1)];
    const lip_end = P.TOTAL_LEN - (P.OUT_H - P.END_H) - P.LIP_SLOPE_GAP;
    cuts.push(box(-1, y0, zt, P.LIP_FREE, y1, P.OUT_H + 1), box(lip_end, y0, zt, P.LEN, y1, P.OUT_H + 1));
    part = part.subtract(U(cuts));

    if (P.FILL > 0) {
      const slab = Manifold.extrude(outline(P.CLEAR, -1, P.LEN), P.FILL).translate(0, 0, zt - P.FILL);
      const z3 = (z) => ([x, y]) => [x, y, z];
      const core = pf.loft(loop2(outline_edges(P.CLEAR - P.LIP + P.FILL, -1, P.LEN)).map(z3(zt - P.FILL)),
        loop2(outline_edges(P.CLEAR - P.LIP, -1, P.LEN)).map(z3(zt)));
      part = part.add(slab.subtract(core).intersect(box(P.LIP_FREE, -1, zt - P.FILL - 1, lip_end, P.OUT_D + 1, zt + 1)));
    }

    const top = P.OUT_H + 10;
    if (P.END_TRI > 0) {
      const yb0 = y0 + P.BOW, yb1 = y1 - P.BOW;
      const prof = [[yb0, P.OUT_H], [yb0 + P.END_TRI, P.END_H], [yb1 - P.END_TRI, P.END_H], [yb1, P.OUT_H], [yb1, top], [yb0, top]];
      part = part.subtract(pf.yz(prof, P.END + 2, P.LEN - 1));
    } else {
      const wedge = [[P.TOTAL_LEN + 1, P.END_H - 1], [P.TOTAL_LEN + 1, top], [P.TOTAL_LEN - (top - P.END_H), top]];
      part = part.subtract(pf.xz(wedge, P.OUT_D + 2, -1));
    }

    // Floor fillets along both walls, bent to follow them, and the fillet at the end stop.
    const e = outline_edges(P.CLEAR, -1, P.LEN);
    const lowY = sideY(e[0]), highY = sideY(e[2]);
    const strip = pf.yz(filletYZ(P.FILLET, zf), P.LEN, 0).refineToLength(4);
    const lowF = strip.warp((v) => { v[1] += lowY(v[0]); });
    const highF = strip.mirror([0, 1, 0]).warp((v) => { v[1] += highY(v[0]); });
    const endF = pf.xz(filletYZ(P.END_FILLET, zf).map(([u, z]) => [P.LEN - u, z]), P.IN_D, y0);
    part = U([part, lowF, highF, endF]);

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
    const body = Manifold.extrude(outline(0, x0), P.MIX_H - P.FOOT_H).translate(0, 0, z0);
    const feet = [x0 + 15, x1 - 15].flatMap((fx) => [y0 + 15, y0 + P.MIX_W - 15].map((fy) =>
      pf.cyl(6, Math.max(P.FOOT_H, 0.01), P.BASE, 32).translate(fx, fy, 0)));
    return U([body, ...feet]);
  }

  // It prints flat on its back, as built.
  return { parts: { sleeve: build() }, device: device() };
}
