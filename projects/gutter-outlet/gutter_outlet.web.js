// Browser port of gutter_outlet.py on manifold-3d. Each function mirrors the one of the same
// name in the .py; the constants (P) are translated from the .py by export_web.py.
function pfModel(P, pf) {
  const { Manifold } = pf;
  const U = (l) => Manifold.union(l.filter(Boolean));
  // A solid along +X: made along Z, then turned so Z becomes X.
  const alongX = (m, x0, y = 0, zc = 0) => m.rotate(0, 90, 0).translate(x0, y, zc);
  const xcyl = (r, x0, length, zc = 0, y = 0) => alongX(pf.cyl(r, length), x0, y, zc);
  const xring = (r_out, r_in, x0, length, zc = 0, y = 0) =>
    alongX(pf.cyl(r_out, length).subtract(pf.cyl(r_in, length + 2, -1)), x0, y, zc);
  const box = (x0, y0, z0, x1, y1, z1) => Manifold.cube([x1 - x0, y1 - y0, z1 - z0]).translate(x0, y0, z0);

  function check_design() {
    pf.check(Math.min(P.WALL, P.FUNNEL_WALL) >= 2 * P.LINE, "a wall is thinner than two lines");
    pf.check(P.R_SP_IN > 5, "the spigot bore is too small for the wall");
    pf.check(P.ZC - P.R_SP_IN <= -P.R_SK_IN + 1e-6, "the floor goes up along the flow: a lip would hold water");
    pf.check(P.ROUND < P.FUNNEL_WALL / 2, "the round is too big for the skirt wall");
  }

  // Edges as point lists in (y, z), each n + 1 points, paired one to one between the two profiles.
  const arc = (r, zc, a0, a1, n) => Array.from({ length: n + 1 }, (_, i) => {
    const a = a0 + ((a1 - a0) * i) / n;
    return [r * Math.cos(a), zc + r * Math.sin(a)];
  });
  const line = (p, q, n) => Array.from({ length: n + 1 }, (_, i) => [p[0] + ((q[0] - p[0]) * i) / n, p[1] + ((q[1] - p[1]) * i) / n]);
  const N_ARC = 64, N_SIDE = 6, N_TOP = 48;

  function d_edges(r, ztop) {
    const e = [arc(r, 0, 0, -Math.PI, N_ARC)];
    if (ztop > 1e-6) e.push(line([-r, 0], [-r, ztop], N_SIDE), line([-r, ztop], [r, ztop], N_TOP), line([r, ztop], [r, 0], N_SIDE));
    else e.push(line([-r, 0], [r, 0], N_ARC));
    return e;
  }
  function c_edges(r, zc, fracs) {
    const e = [arc(r, zc, 0, -Math.PI, N_ARC)];
    const total = fracs.reduce((a, b) => a + b, 0);
    let a0 = Math.PI;
    const counts = fracs.length === 1 ? [N_ARC] : [N_SIDE, N_TOP, N_SIDE];
    fracs.forEach((f, i) => {
      const a1 = a0 - (Math.PI * f) / total;
      e.push(arc(r, zc, a0, a1, counts[i]));
      a0 = a1;
    });
    return e;
  }
  // One loop from the edges, each edge without its last point, which starts the next edge.
  const loop = (edges, x) => edges.flatMap((e) => e.slice(0, -1)).map(([y, z]) => [x, y, z]);
  const ruled_loft = (d, xd, c, xc) => pf.loft(loop(d, xd), loop(c, xc));

  function build() {
    check_design();
    let skirt = xring(P.R_SK_OUT, P.R_SK_IN, 0, P.SKIRT_L).subtract(box(-1, -P.R_SK_OUT - 2, P.SKIRT_TOP, P.SKIRT_L + 1, P.R_SK_OUT + 2, 100));
    if (P.ROUND > 0) {
      // The rounds on the top cut and on the arcs of the open end.
      const R = P.ROUND, L = P.SKIRT_L, z = P.SKIRT_TOP;
      const ends = [pf.corner(P.R_SK_OUT, L, 1, 1, R), pf.corner(P.R_SK_IN, L, -1, 1, R)].map((c) => pf.revolve(c).rotate(0, 90, 0));
      const yo = Math.sqrt(P.R_SK_OUT ** 2 - z * z), yi = Math.sqrt(P.R_SK_IN ** 2 - z * z);
      const tops = [[yo, 1], [yi, -1], [-yo, -1], [-yi, 1]].map(([y, s]) => pf.yz(pf.corner(y, z, s, 1, R), L + 2, -1));
      skirt = skirt.subtract(U([...ends, ...tops]));
    }
    const r_end = P.R_SP_IN + P.FUNNEL_WALL;
    let outer = ruled_loft(d_edges(P.R_FN_OUT, P.FUNNEL_WALL), 0, c_edges(r_end, P.ZC, [P.FUNNEL_WALL, 2 * P.R_FN_OUT, P.FUNNEL_WALL]), P.X_B);
    const inner = ruled_loft(d_edges(P.R_SK_IN + 0.3, 0), 1.0, c_edges(P.R_SP_IN, P.ZC, [1.0]), P.X_B - 0.01);
    if (P.LID_START > 0) outer = outer.subtract(box(-P.LID_START, -P.R_FN_OUT - 2, P.SKIRT_TOP, 1, P.R_FN_OUT + 2, 100));
    pf.check(P.R_COLLAR >= r_end, "the collar is smaller than the end of the funnel");
    const spigot = xcyl(P.R_SP_OUT, P.X_TIP, P.SPIGOT_L + 0.5, P.ZC);
    const collar = xcyl(P.R_COLLAR, P.X_B - 0.5, 3.5, P.ZC);
    const cone = alongX(pf.cone(P.R_SP_OUT, P.R_COLLAR, P.CONE_H, 0, 144), P.X_B - 0.5 - P.CONE_H, 0, P.ZC);
    return U([outer, skirt, spigot, collar, cone]).subtract(inner).subtract(xcyl(P.R_SP_IN, P.X_TIP - 1, P.SPIGOT_L + 0.99, P.ZC));
  }

  function device() {
    const r = P.GUTTER_ID / 2 + P.SHEET;
    let gutter = xring(r, P.GUTTER_ID / 2, 0, P.SKIRT_L + 30).subtract(box(-5, -r - 2, 0, P.SKIRT_L + 35, r + 2, 100));
    for (const [d, side] of [[P.BEAD_D, -1], [P.HOOK_D, 1]])
      if (d > 0) gutter = gutter.add(xring(d / 2, Math.max(d / 2 - P.SHEET, 0.1), 0, P.SKIRT_L + 30, 0, side * (r + d / 2 - P.SHEET)));
    const pipe = xring(P.PIPE_OD / 2, P.PIPE_OD / 2 - P.PIPE_WALL, P.X_TIP - 30, P.SPIGOT_L + 30 - P.CONE_H - 0.5, P.ZC);
    return gutter.add(pipe);
  }

  // Print orientation: the spigot tip on the bed, -X down.
  return { parts: { outlet: build() }, device: device(), printFlip: { outlet: [0, -90, 0] } };
}
