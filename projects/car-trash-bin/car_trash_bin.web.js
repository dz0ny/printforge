// car_trash_bin.py's geometry for the browser, on manifold-3d through pf_kit.
// One function per function of the .py, same names and order; the sizes come from
// pfParams(), which export_web.py translates from the .py, so only shapes live here.
function pfModel(P, pf) {
  const tooth_hw = (x) => P.THREAD_TIP / 2 + (P.THREAD_D - x);

  function check_design() {
    pf.check(Math.min(P.WALL, P.RING_WALL) >= 2 * P.LINE, "a wall is thinner than two lines");
    pf.check(P.R_BOT <= P.R_OUT, "the cup holder bottom is wider than its top");
    pf.check(P.HOLDER_DEPTH > P.Z_LEDGE + 5, "the cup holder is too shallow for the base");
    pf.check(P.Z_RIBS[1] - P.Z_RIBS[0] > 10 || P.TEXTURE === 0, "no room for the grip texture: make the bin taller");
    pf.check(P.R_LAND < P.R_NECK_IN - 1, "the opening is wider than the neck: the disc has no land to sit on");
    pf.check(P.R_STUB_IN > 20, "the stub is too narrow");
    if (P.TEXT.trim())
      pf.check(P.TEXT_SIZE <= P.Z_RIBS[1] - P.Z_RIBS[0] - 4, "the lettering is taller than the grip zone: make it smaller");
  }

  // thread(r_root, z0, h, groove): the tooth bottom starts at z0, the helix carries h of tooth centre.
  function thread(r_root, z0, h, groove = false) {
    const c = groove ? P.THREAD_FIT * Math.SQRT2 : 0;
    const [x0, x1] = groove ? [-0.5, P.THREAD_D + P.THREAD_FIT] : [-0.05, P.THREAD_D];
    const zc = z0 + tooth_hw(0);
    return pf.thread({ rRoot: r_root, P: P.PITCH, x0, x1, hw: (x) => tooth_hw(x) + c, zc0: zc, zc1: zc + h });
  }

  function body() {
    const outer = pf.revolve([
      [0, P.Z_STUB], [P.R_STUB, P.Z_STUB], [P.R_STUB, P.Z_JOINT], [P.R_STUB + P.SHOULDER, P.Z_LEDGE], [P.R_BOT, P.Z_LEDGE],
      [P.R_OUT, P.HOLDER_DEPTH], [P.R_OUT, P.Z_NECK], [P.R_NECK, P.Z_NECK], [P.R_NECK, P.Z_NECK_TOP], [0, P.Z_NECK_TOP]]);
    const z_in0 = P.Z_STUB + P.FLOOR_T, z_a = P.Z_JOINT + 1.0, r_mid = P.R_OUT - P.WALL;
    const r_bot_in = P.R_BOT - P.WALL + (P.R_OUT - P.R_BOT) * (z_a + (r_mid - P.R_STUB_IN) - P.Z_LEDGE) / (P.HOLDER_DEPTH - P.Z_LEDGE);
    const r_b = Math.min(r_bot_in, r_mid), z_b = z_a + (r_b - P.R_STUB_IN);
    const z_c = P.Z_NECK - (r_mid - P.R_NECK_IN) - 1.0, z_d = z_c + (r_mid - P.R_LAND);
    pf.check(z_d < P.Z_NECK_TOP - 1.0, "the neck is too short for the cone to the disc land");
    const cavity = pf.revolve([
      [0, z_in0], [P.R_STUB_IN, z_in0], [P.R_STUB_IN, z_a], [r_b, z_b], [r_mid, Math.max(P.HOLDER_DEPTH, z_b + 0.1)],
      [r_mid, z_c], [P.R_LAND, z_d], [P.R_LAND, P.Z_NECK_TOP + 1], [0, P.Z_NECK_TOP + 1]]);
    let b = outer.subtract(cavity);
    b = pf.union([b,
      thread(P.R_STUB, P.Z_STUB + 1.5, P.STUB_L - 3.0 - 2 * tooth_hw(0)),
      thread(P.R_NECK, P.Z_NECK + 1.2, P.Z_NECK_TOP - P.Z_NECK - 2.4 - 2 * tooth_hw(0) - 1.0)]);
    const word = lettering();
    if (word) b = b.add(word);
    return texture(b);
  }

  const ring_ridge = (z) => {
    const r0 = P.R_OUT - 0.3;
    return pf.revolve([[r0, z - P.TOOTH], [P.R_OUT + P.TEX_PROUD, z - P.TOOTH + P.TEX_PROUD + 0.3],
      [P.R_OUT + P.TEX_PROUD, z + P.TOOTH - P.TEX_PROUD - 0.3], [r0, z + P.TOOTH]]);
  };

  let _text = undefined;
  const textSketch = () => (_text === undefined ? (_text = P.TEXT.trim() ? pf.text(P.TEXT.trim(), P.TEXT_SIZE) : null) : _text);

  function label_zone() {
    const t = textSketch();
    if (!t) return null;
    const zc = (P.Z_RIBS[0] + P.Z_RIBS[1]) / 2, sx = t.max[0] - t.min[0], sy = t.max[1] - t.min[1];
    return [((sx / 2 + 3.0) / P.R_OUT) * 180 / Math.PI, zc - sy / 2 - 3.0, zc + sy / 2 + 3.0];
  }

  function in_label(angle, zc, half_w, half_h) {
    const zone = label_zone();
    if (!zone) return false;
    const da = Math.abs((((angle + 90 + 180) % 360) + 360) % 360 - 180);
    return da < zone[0] + (half_w / P.R_OUT) * 180 / Math.PI && zc + half_h > zone[1] && zc - half_h < zone[2];
  }

  function texture(b) {
    const [z0, z1] = P.Z_RIBS, h = z1 - z0;
    if (P.TEXTURE === 1) {
      const r_c = P.R_OUT + P.TEX_PROUD - P.GRIP_D / 2, gr = P.GRIP_D / 2;
      const rib = (za, zb) => pf.union([
        pf.cone(0.01, gr, gr, 0, 24), pf.cyl(gr, zb - za - gr, gr, 24), pf.sphere(gr, 24).translate(0, 0, zb - za),
      ]).translate(r_c, 0, za);
      const full = rib(z0, z1), zone = label_zone(), ribs = [];
      for (let i = 0; i < P.TEX_COUNT; i++) {
        const a = (360 * i) / P.TEX_COUNT;
        if (!in_label(a, (z0 + z1) / 2, gr, h / 2)) { ribs.push(full.rotate(0, 0, a)); continue; }
        for (const [za, zb] of [[z0, zone[1] - gr], [zone[2] + gr, z1]])
          if (zb - za > 2 * P.GRIP_D) ribs.push(rib(za, zb).rotate(0, 0, a));
      }
      return pf.union([b, ...ribs]);
    }
    if (P.TEXTURE === 2) {
      const n = Math.floor((h - 2 * P.TOOTH) / P.TEX_PITCH) + 1, zs = [];
      for (let i = 0; i < n; i++) zs.push(z0 + P.TOOTH + (h - 2 * P.TOOTH - (n - 1) * P.TEX_PITCH) / 2 + i * P.TEX_PITCH);
      return pf.union([b, ...zs.map(ring_ridge)]);
    }
    if (P.TEXTURE === 3) {
      const step = 360 / P.TEX_COUNT;
      const w = (2 * Math.PI * P.R_OUT) / P.TEX_COUNT * 0.78, hd = w * 1.25, dz = hd / 2 + 0.6;
      // A 38 degree draft on a rhombus is a scale about its centre: every edge moves in by the inset.
      const ht = P.TEX_PROUD + 0.3, inset = ht * Math.tan((38 * Math.PI) / 180);
      const apothem = (w / 2) * (hd / 2) / Math.hypot(w / 2, hd / 2);
      const stud = pf.taper([[-w / 2, 0], [0, -hd / 2], [w / 2, 0], [0, hd / 2]], ht, 1 - inset / apothem)
        .translate(0, 0, -0.3).rotate(90, 0, 0).translate(0, -P.R_OUT, 0);
      const studs = [];
      for (let r = 0; r < Math.floor((h - hd) / dz) + 1; r++) {
        const zc = z0 + hd / 2 + r * dz;
        for (let i = 0; i < P.TEX_COUNT; i++) {
          const a = (i + 0.5 * (r % 2)) * step;
          if (!in_label(-90 + a, zc, w / 2, hd / 2)) studs.push(stud.translate(0, 0, zc).rotate(0, 0, a));
        }
      }
      return pf.union([b, ...studs]);
    }
    return b;
  }

  function lettering() {
    const t = textSketch();
    if (!t) return null;
    const hgt = (P.TEXTURE ? P.TEX_PROUD : 0) + P.TEXT_PROUD;
    const length = t.max[0] - t.min[0] + 2;
    pf.check((length / P.R_OUT) * 180 / Math.PI < 300, "the lettering is longer than the tube is round: use fewer or smaller letters");
    const slab = t.cs.extrude(hgt + 0.5).translate(0, 0, -0.5);
    const zm = (P.Z_RIBS[0] + P.Z_RIBS[1]) / 2;
    return pf.wrap(slab, P.R_OUT, (t.min[0] + t.max[0]) / 2, (t.min[1] + t.max[1]) / 2, zm);
  }

  function base() {
    const bevel_r0 = P.R_STUB + 0.5;
    const cup = pf.revolve([
      [0, 0], [P.R_BOT, 0], [P.R_BOT, P.Z_LEDGE], [bevel_r0 + P.SHOULDER, P.Z_LEDGE],
      [P.R_STUB + P.THREAD_FIT, P.Z_JOINT - (bevel_r0 - P.R_STUB - P.THREAD_FIT)], [P.R_STUB + P.THREAD_FIT, P.BASE_FLOOR],
      [0, P.BASE_FLOOR]]);
    const z0 = P.BASE_FLOOR + 0.8;
    return cup.subtract(thread(P.R_STUB, z0, P.Z_LEDGE - z0 + 2, true));
  }

  function ring() {
    let r = pf.revolve([
      [P.R_NECK + P.THREAD_FIT, P.Z_RING + P.THREAD_D + 0.3], [P.R_NECK_GROOVE + 0.3, P.Z_RING], [P.R_OUT, P.Z_RING],
      [P.R_OUT, P.BIN_H - 1.0], [P.R_OUT - 1.0, P.BIN_H], [P.R_LAND + 1.0, P.BIN_H], [P.R_LAND, P.BIN_H - 1.0],
      [P.R_LAND, P.Z_LIP], [P.R_NECK + P.THREAD_FIT, P.Z_LIP]]);
    const top = P.Z_LIP - 0.3 - 2 * (tooth_hw(-0.5) + P.THREAD_FIT * Math.SQRT2), z0 = P.Z_RING - 6.0;
    r = r.subtract(thread(P.R_NECK, z0, top - z0, true));
    if (P.RING_NOTCHES) {
      const notch = pf.cyl(1.0, P.BIN_H, 0, 24).translate(P.R_OUT + 0.4, 0, 0), cuts = [];
      for (let i = 0; i < P.RING_NOTCHES; i++) cuts.push(notch.rotate(0, 0, (360 * (i + 0.5)) / P.RING_NOTCHES));
      r = r.subtract(pf.union(cuts));
    }
    return r;
  }

  function slit(a) {
    const rs = P.R_LAND - 2.0, ca = Math.cos((a * Math.PI) / 180), sa = Math.sin((a * Math.PI) / 180);
    const end = [rs * ca, rs * sa];
    const mid = [0.5 * end[0] - P.SLIT_SWIRL * rs * sa, 0.5 * end[1] + P.SLIT_SWIRL * rs * ca];
    return pf.stroke(P.SLIT_SWIRL > 0 ? pf.arc3([0, 0], mid, end) : [[0, 0], end], P.SLIT_W);
  }

  function disc() {
    let sk = pf.CrossSection.circle(P.R_DISC, 144);
    for (let i = 0; i < P.SLITS; i++) sk = sk.subtract(slit((360 * i) / P.SLITS));
    return sk.extrude(P.TPU_T).translate(0, 0, P.Z_NECK_TOP);
  }

  function device() {
    const r0 = P.HOLDER_BOT_D / 2, r1 = P.HOLDER_D / 2;
    return pf.revolve([[0, -2], [r0 + 2, -2], [r1 + 2, P.HOLDER_DEPTH], [r1, P.HOLDER_DEPTH], [r0, 0], [0, 0]]);
  }

  check_design();
  return {
    parts: { body: body(), base: base(), ring: ring(), disc: disc() },
    device: device(),
    printFlip: { ring: true },
  };
}
