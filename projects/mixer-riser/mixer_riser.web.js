// Browser port of mixer_riser.py on manifold-3d. Each function mirrors the one of the same
// name in the .py; the constants (P) are translated from the .py by export_web.py.
function pfModel(P, pf) {
  const { Manifold, CrossSection } = pf;
  const U = (l) => Manifold.union(l.filter(Boolean));

  function check_design() {
    const c = pf.check;
    c(P.PITCH >= P.HEAD_D + 0.5, `the two heads of a pair would touch: pitch ${P.PITCH.toFixed(1)}, heads ${P.HEAD_D}`);
    c(P.PITCH + P.HEAD_D + 10 <= P.BRK_W, "the bracket is narrower than its pair of screws");
    c(P.EDGE_GAP > P.T / Math.cos(P.ANG) + P.T + 2, "the ledge needs room under the stub: raise EDGE_GAP");
    c(2 * P.JOINT_W + 2 * P.JOINT_FLARE + 20 <= P.PLATE_L, "the plate is too short for the tongue and the socket");
    c(P.PLATE_L + P.PLATE_BACK >= P.PATTERN + 10, "the plate is shorter than the sleeve's pattern");
    c(P.HALF_Y + P.JOINT <= 250, "a side piece is taller than the bed when printed on its side");
  }

  // The slope plane: x along the slope, normal up, through (0, 0, UNDER_REAR_Z); w is the offset.
  const onSlope = (m, w = 0) => m.translate(0, 0, w).rotate(0, P.TILT, 0).translate(0, 0, P.UNDER_REAR_Z);

  function bracket_profile() {
    const arm_top_rear = [-P.ARM_T, P.UNDER_REAR_Z + P.ARM_T * Math.tan(P.ANG)];
    let pts = [[-P.ARM_T, -P.BASE_DOWN], [0, -P.BASE_DOWN], [0, P.PANEL_TOP], [P.LEDGE, P.PANEL_TOP], [P.LEDGE, P.PANEL_TOP + P.T],
      [0, P.PANEL_TOP + P.T], [0, P.UNDER_REAR_Z], arm_top_rear];
    if (P.LEDGE <= 0) pts = [[-P.ARM_T, -P.BASE_DOWN], [0, -P.BASE_DOWN], [0, P.UNDER_REAR_Z], arm_top_rear];
    // ROUND on the two bottom corners of the base plate, drawn into the outline.
    if (P.ROUND > 0) {
      const R = P.ROUND, arc = (cx, cy, a0, a1) => Array.from({ length: 13 }, (_, i) => {
        const a = ((a0 + ((a1 - a0) * i) / 12) * Math.PI) / 180;
        return [cx + R * Math.cos(a), cy + R * Math.sin(a)];
      });
      pts = [...arc(-P.ARM_T + R, -P.BASE_DOWN + R, 180, 270), ...arc(-R, -P.BASE_DOWN + R, 270, 360), ...pts.slice(2)];
    }
    return pts;
  }

  function joint_shape(x0, length, w_root, w_tip) {
    const cx = x0 + w_root / 2;
    return [[cx - w_root / 2, 0], [cx + w_root / 2, 0], [cx + w_tip / 2, length], [cx - w_tip / 2, length]];
  }

  function side_piece(right = false) {
    let body = pf.xz(bracket_profile(), P.BRK_W, P.PLATE_MARGIN);
    if (P.GUSSET) {
      const reach = P.UNDER_REAR_Z - (P.PANEL_TOP + P.T);
      const tri = [[0, P.UNDER_REAR_Z], [0, P.PANEL_TOP + P.T], [reach * Math.cos(P.ANG), P.UNDER_REAR_Z - reach * Math.sin(P.ANG)]];
      body = body.add(pf.xz(tri, P.BRK_W, P.PLATE_MARGIN));
    }
    const holes = [P.PLATE_MARGIN + P.BRK_W / 2 - P.PITCH / 2, P.PLATE_MARGIN + P.BRK_W / 2 + P.PITCH / 2].map((y) =>
      pf.cyl(P.SCREW_D / 2 + 0.25, P.ARM_T + 2, 0, 48).rotate(0, 90, 0).translate(-P.ARM_T - 1, y, 0));
    body = body.subtract(U(holes));
    const x_low = 10, x_high = P.PLATE_L - 10 - P.JOINT_W;
    const [tongue_x, socket_x] = right ? [x_high, x_low] : [x_low, x_high];
    const tx = joint_shape(tongue_x, P.JOINT, P.JOINT_W, P.JOINT_W + 2 * P.JOINT_FLARE);
    const H = P.HALF_Y;
    const outline = [[-P.PLATE_BACK, 0], [P.PLATE_L, 0], [P.PLATE_L, H], [tx[1][0], H], [tx[2][0], H + P.JOINT],
      [tx[3][0], H + P.JOINT], [tx[0][0], H], [-P.PLATE_BACK, H]];
    const socket = joint_shape(socket_x - P.JOINT_FIT, P.JOINT + P.JOINT_FIT,
      P.JOINT_W + 2 * P.JOINT_FIT, P.JOINT_W + 2 * P.JOINT_FLARE + 2 * P.JOINT_FIT);
    const cut2 = CrossSection.union([pf.poly(socket.map(([x, y]) => [x, H - y])),
      ...[-1, 1].map((sx) => CrossSection.circle(P.SLEEVE_SCREW_D / 2 + 0.25, 32).translate([P.S_MID + (sx * P.PATTERN) / 2, H - P.PATTERN / 2]))]);
    const plate = onSlope(Manifold.extrude(pf.poly(outline), P.T))
      .subtract(onSlope(Manifold.extrude(cut2, P.T + 2), -1));
    return body.add(plate);
  }

  function device() {
    const span = P.OUTER + 2 * P.BRK_W;
    const panel = Manifold.cube([2, span, P.PANEL_TOP + P.BASE_DOWN + 10]).translate(0.5, -span / 2, -P.BASE_DOWN - 10);
    const drop = P.TOP_DEPTH * Math.tan((P.TOP_TILT * Math.PI) / 180);
    const top = pf.xz([[0.5, P.PANEL_TOP], [P.TOP_DEPTH, P.PANEL_TOP - drop], [P.TOP_DEPTH, P.PANEL_TOP - drop - 6], [0.5, P.PANEL_TOP - 6]], span);
    const sleeve = onSlope(Manifold.cube([P.SLEEVE_L, P.SLEEVE_W, P.SLEEVE_T]).translate(P.S_MID - P.SLEEVE_L / 2, -P.SLEEVE_W / 2, 0), P.T);
    return U([panel, top, sleeve]);
  }

  check_design();
  // The left piece, and the right one mirrored with tongue and socket swapped, so they interlock.
  const left = side_piece().translate(0, -P.HALF_Y, 0);
  const right = side_piece(true).mirror([0, 1, 0]).translate(0, P.HALF_Y, 0);
  // Each prints on its side, the profile face on the bed: the two turn opposite ways.
  return { parts: { left, right }, device: device(), printFlip: { left: [90, 0, 0], right: [-90, 0, 0] } };
}
