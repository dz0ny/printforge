// Browser port of cocoa_dispenser.py on manifold-3d. Each function mirrors the one of the same
// name in the .py; the constants (P) are translated from the .py by export_web.py.
// Not ported: the tongue and interference checks that the .py runs on export, and the plate STL.
function pfModel(P, pf) {
  const { Manifold, CrossSection } = pf;
  const rad = (d) => (d * Math.PI) / 180;
  const deg = (r) => (r * 180) / Math.PI;

  // smlibpy helpers.
  const cyl = (d, h, z = 0, seg) => pf.cyl(d / 2, h, z, seg);
  const rect = (w, d, h, cx = 0, cy = 0, z = 0) => Manifold.cube([w, d, h]).translate(cx - w / 2, cy - d / 2, z);
  const U = (list) => Manifold.union(list.filter(Boolean));
  // A polygon drawn in (x, z) on Plane.XZ and extruded w across Y, centred on y = 0.
  const xz = (pts, w) => Manifold.extrude(pf.poly(pts), w).rotate(90, 0, 0).translate(0, w / 2, 0);
  const topFrame = (s, zt) => s.rotate(180, 0, 0).translate(0, 0, zt);
  // 2D sketches, as CrossSections.
  const C2 = (r, x = 0, y = 0, seg = 64) => CrossSection.circle(r, seg).translate([x, y]);
  const ell = (rx, ry, x = 0, y = 0) => CrossSection.circle(1, 64).scale([rx, ry]).translate([x, y]);
  const U2 = (list) => CrossSection.union(list);
  const strokeR = pf.strokeRound;                         // Stroke(path, w): round ends
  const bridge = (a, b, w) => pf.stroke([a, b], w);        // ends="flat"
  const arcPts = (r, a0, a1, cx = 0, cy = 0, n = 48) =>
    Array.from({ length: n + 1 }, (_, i) => {
      const a = rad(a0 + ((a1 - a0) * i) / n);
      return [cx + r * Math.cos(a), cy + r * Math.sin(a)];
    });
  const slotY = (len, w) => strokeR([[0, -(len - w) / 2], [0, (len - w) / 2]], w);  // Slot(len, w, rotation=90)
  const arcSlot = (r, w, angle, rot) => strokeR(arcPts(r, rot, rot + angle), w);
  const reach = (cs) => Math.max(...cs.toPolygons().flat().map(([x, y]) => Math.hypot(x, y)));
  const centred = (cs) => {
    const b = cs.bounds();
    return cs.translate([-(b.min[0] + b.max[0]) / 2, -(b.min[1] + b.max[1]) / 2]);
  };

  // Spring and tongue estimates.
  function coil_section() {
    const t = (P.TS_OD - P.TS_ID) / 2, a = Math.max(t, P.TS_COIL), b = Math.min(t, P.TS_COIL);
    return [a, b, (1 / 3 - 0.21 * (b / a) * (1 - (b / a) ** 4 / 12)) * a * b ** 3];
  }
  function spring_rate() {
    const d = (P.TS_OD + P.TS_ID) / 2;
    return (P.TS_STARTS * 4 * P.PETG_G * coil_section()[2]) / (Math.PI * d ** 3 * P.TS_TURNS);
  }
  function coil_strain() {
    const [a, b] = coil_section();
    const torque = ((spring_rate() * (P.PRELOAD + P.STROKE)) / P.TS_STARTS) * (P.TS_OD + P.TS_ID) / 4;
    return (torque * (3 * a + 1.8 * b)) / (a ** 2 * b ** 2) / P.PETG_G;
  }
  function rib_joint() {
    return P.SIEVE_REST + P.SIEVE_T + (P.SIEVE_D / 2 - P.SKIRT_W) / Math.tan(rad(P.RIB_LEAN));
  }
  function last_crest() {
    const point = P.TIP_Z + P.NUB_HALF - P.ROD_BOT;
    return Math.min(...Array.from({ length: P.RACK_TEETH + 1 }, (_, k) => P.RACK_Z0 + k * P.RACK_PITCH - point)
      .filter((p) => p > 1e-6));
  }
  function tongue_bend() {
    const at_nub = P.TONGUE_BITE + P.ROD_PLAY;
    return [at_nub, at_nub * (1 + (3 * P.NUB_HALF) / (2 * P.TONGUE_LEVER))];
  }
  function return_budget() {
    const tip = (3 * P.PETG_E * ((P.TONGUE_W * P.TONGUE_T ** 3) / 12) * P.TONGUE_BITE) / P.TONGUE_LEVER ** 3;
    const flank = Math.atan(P.RACK_DEPTH / (P.RACK_PITCH / 2));
    const climb = tip * (Math.tan(flank + Math.atan(P.TOOTH_MU)) + P.TOOTH_MU);
    const have = P.PRINT_SPRING ? spring_rate() * (P.PRELOAD + last_crest()) - P.SIEVE_LOAD : NaN;
    return [have, climb, deg(flank)];
  }

  // Stencil drawings.
  function heart_points(w, n = 120) {
    const s = w / 32, pts = [];
    for (let k = 0; k < n; k++) {
      const t = (2 * Math.PI * k) / n;
      pts.push([16 * Math.sin(t) ** 3 * s,
        (13 * Math.cos(t) - 5 * Math.cos(2 * t) - 2 * Math.cos(3 * t) - Math.cos(4 * t)) * s]);
    }
    const ys = pts.map((p) => p[1]), mid = (Math.max(...ys) + Math.min(...ys)) / 2;
    return pts.map(([x, y]) => [x, y - mid]);
  }
  function year_2027(b) {
    const s = 3.6, w = 11.0, h = 20.0, pitch = 12.8, cx = w / 2 - s / 2, cy = h / 2 - s / 2;
    const two = strokeR([...pf.arc3([-cx, cy - cx], [0, cy], [cx, cy - cx]), [-cx, -cy], [cx, -cy]], s);
    let zero = slotY(h, w).subtract(slotY(h - 2 * s, w - 2 * s));
    zero = zero.subtract(U2([bridge([0, h / 2 + 1], [0, h / 2 - s - 1], b), bridge([0, -h / 2 - 1], [0, -h / 2 + s + 1], b)]));
    const seven = strokeR([[-cx, cy], [cx, cy], [-1.2, -cy]], s);
    return U2([two.translate([-1.5 * pitch, 0]), zero.translate([-0.5 * pitch, 0]),
      two.translate([0.5 * pitch, 0]), seven.translate([1.5 * pitch, 0])]);
  }
  function bear_face(b) {
    let head = U2([C2(16, 0, -2), C2(6.5, -12.5, 11), C2(6.5, 12.5, 11)]);
    const eyes = U2([C2(2.3, -5.5, 1.5), C2(2.3, 5.5, 1.5)]);
    const muzzle = ell(7.5, 5.8, 0, -7.5), nose = ell(3.2, 2.2, 0, -5.2);
    const mouth = U2([strokeR([[0, -6.5], ...pf.arc3([0, -9], [-1.6, -10.4], [-3.2, -9.2])], 1.2),
      strokeR(pf.arc3([0, -9], [1.6, -10.4], [3.2, -9.2]), 1.2)]);
    head = head.subtract(U2([bridge([-5.5, 1.5], [-5.5, -5], b), bridge([5.5, 1.5], [5.5, -5], b), bridge([0, -7.5], [0, -20], b),
      bridge([-5, -8.5], [-18, -9.5], b), bridge([5, -8.5], [18, -9.5], b)]));
    return head.subtract(eyes).subtract(muzzle.subtract(nose).subtract(mouth));
  }
  function smiling_face(b) {
    let face = C2(24);
    const eye = ell(3.0, 4.2, -8, 8);
    const wink = strokeR(pf.arc3([4, 7], [8.5, 10], [13, 7]), 2.6);
    const grin = arcSlot(14, 4.2, 150, 195).translate([0, 4]);
    const tongue = C2(4, 4.5, -11.5).subtract(strokeR([[4.5, -9.5], [4.5, -13]], 1.2));
    const ends = [195, 345].map((a) => [14 * Math.cos(rad(a)), 4 + 14 * Math.sin(rad(a))]);
    for (const [x, y] of [[-8, 8], [8.5, 10], ...ends]) {
      const d = Math.hypot(x, y - 4);
      face = face.subtract(bridge([x, y], [x + (x / d) * 30, y + ((y - 4) / d) * 30], b));
    }
    return face.subtract(U2([eye, wink, grin, tongue]));
  }
  function euro_sign() {
    const bars = U2([strokeR([[-24, 3.4], [6, 3.4]], 3.4), strokeR([[-24, -3.4], [6, -3.4]], 3.4)]);
    return U2([arcSlot(17, 5.0, 280, 40), bars]);
  }
  const STENCILS = ["heart", "2027", "bear", "smile", "euro"];
  const SHAPES = { "2027": year_2027, bear: bear_face, smile: smiling_face, euro: euro_sign };
  const FINEST = { heart: P.SHAPE_W, "2027": 3.6, bear: 1.2, smile: 1.2, euro: 3.4 };
  const heartCS = () => pf.poly(heart_points(P.SHAPE_W));
  const shape_scale = (name) => name === "heart" ? 1 : reach(heartCS()) / reach(centred(SHAPES[name](P.BRIDGE)));
  function stencil_cut(name) {
    if (name === "heart") return heartCS();
    const f = shape_scale(name);
    return centred(SHAPES[name](P.BRIDGE / f)).scale([f, f]);
  }

  function check_design() {
    const c = pf.check;
    c(P.SIEVE_HOLE >= 2 * P.NOZZLE, "sieve holes this small close up");
    c(P.SIEVE_PITCH - P.SIEVE_HOLE >= 2 * P.LINE - 0.01, "sieve webs thinner than two lines");
    c(P.SHAPE_W < P.SIEVE_D - 4, "the shape is wider than the sieve area");
    const shape_r = reach(heartCS());
    c(shape_r < P.COLLAR_ID / 2 - 0.5, `the shape reaches ${shape_r.toFixed(1)} mm, past the collar`);
    const name = STENCILS[P.STENCIL];
    c(name !== undefined, "no such stencil");
    c(FINEST[name] * shape_scale(name) >= 2 * P.LINE, `the finest line of the ${name} is under two lines wide: raise SHAPE_W`);
    c(P.GROOVE_FLOOR >= 1.5, "too little body wall under the bayonet grooves");
    c(P.BAY_WALL - P.LUG_D - 0.2 >= 2 * P.LINE, "the body wall behind the grooves is thinner than two lines");
    c(P.HOP_D / 2 + P.GRIP_PROUD <= P.HOP_ID / 2 + P.BAY_WALL, "the grip ribs stick out past the bayonet band they stand on");
    if (P.EAR_L > 0 && P.EAR_H > 0) c(P.FLANGE_D / 2 + P.EAR_L > P.EAR_IN + 4, "the ear tabs are under 4 mm deep: lengthen EAR_L");
    const bite = P.COLLAR_OD / 2 + P.SNAP_BEAD - P.HOP_ID / 2;
    c(0.2 <= bite && bite <= 0.5, `the snap beads bite ${bite.toFixed(2)} mm into the body groove: 0.2 to 0.5 holds and still comes off`);
    c(P.BOT_WALL - P.SNAP_BEAD >= 3 * P.LINE, "the body wall behind the snap groove is thinner than three lines");
    c(P.BOT_WALL - (P.KEY_D - P.STENCIL_PLAY + 0.25) >= 2 * P.LINE, "the body wall behind the key slot is thinner than two lines");
    c(P.SNAP_Z + P.SNAP_FLAT / 2 + P.SNAP_BEAD < P.COLLAR_H, "the snap bead reaches past the collar top");
    c(P.KEY_H <= P.GUIDE_H + 0.01, "the key stands higher than the guide ring it leans on");
    c(P.KEY_H + 0.25 < P.SNAP_Z - P.SNAP_FLAT / 2 - P.SNAP_BEAD - 0.5, "the key slot reaches the snap groove");
    const tab_strain = (1.5 * bite * P.COLLAR_W) / P.SNAP_Z ** 2;
    c(tab_strain < 0.012, `a snap tab strains ${(tab_strain * 100).toFixed(1)}% going in: thin COLLAR_W or lower SNAP_BEAD`);
    c(P.TWIST > P.LUG_A + 4, "the twist is too short to move the lug past the entry slot");
    c(P.DROP_H >= 8, "the drop chamber is too low for an even cloud");
    if (P.PULL_KNOB) {
      const sock = (P.ROD_SQ + 2 * P.KNOB_FIT) * Math.sqrt(2);
      c(P.NECK_D >= sock + 2 * 4 * P.LINE, "the neck wall outside the socket corners is thinner than four lines");
      c(P.KNOB_D >= P.NECK_D + 12, "the knob lip is under 6 mm a side: too little to pull on");
      c(P.NECK_H >= 12, "under 12 mm of finger room under the knob head");
      c(P.KNOB_SOCKET <= P.NECK_H + P.KNOB_HEAD - 3, "the socket comes within 3 mm of the knob top");
      c(P.PIN_D / 2 + 1.5 <= P.KNOB_SOCKET / 2 && P.KNOB_SOCKET / 2 <= P.NECK_H - P.PIN_D / 2 - 1.5, "the pin hole is not inside the neck");
      c(P.ROD_SQ - P.PIN_D >= 4 * P.LINE, "the rod beside the pin hole is thinner than two lines a side");
      const teeth = P.STROKE / P.RACK_PITCH;
      c(Math.abs(teeth - Math.round(teeth)) < 0.01, "the stroke is not a whole number of teeth, so the tongue would rest bent on a " +
        "flank with the knob down: make STROKE a multiple of RACK_PITCH");
      c(P.NECK_D / 2 + 1 < P.HOP_ID / 2 - P.LID_FIT - 4 * P.LINE - 6, "the neck leaves under 5 mm of pour opening");
    } else {
      c(P.SPRING_ID > P.ROD_D + 1, "the spring does not clear the rod's diagonal");
      c(P.SPRING_OD + 0.5 <= P.BTN_CAV_D && P.SPRING_OD + 0.5 <= P.SEAT_D, "the spring does not fit");
      c(P.SPRING_REST < P.SPRING_L, "no spring preload: shorten BTN_CAV or use a longer spring");
      c(P.SPRING_PRESSED > P.SPRING_SOLID + 0.5, "the spring goes solid before the button lands");
      c(P.ROD_TOP - P.BTN_Z + P.BTN_TOP - P.SOCKET > 0, "the rod does not reach the button socket");
      c(P.BTN_CAV_D > P.ROD_D + 2, "the rod's diagonal does not fit the button cavity");
      c(P.BTN_CAV > 3, "the spring is too short for this stroke");
      c(P.SEAT_D < P.HOP_D - 6, "the spring seat is wider than the lid");
      c(P.SPRING_ID > P.HUB_D + 1, "the hub does not fit inside the spring");
      if (P.PRINT_SPRING) {
        c((P.TS_OD - P.TS_ID) / 2 >= 4 * P.LINE && P.TS_COIL >= 6 * P.LAYER - 0.01, "the spring coils are too thin to print");
        c(P.TS_SLOT >= 5 * P.LAYER, "the slots are so low that a sagging ceiling closes them");
        c((P.LAYER * Math.PI * P.TS_OD) / P.TS_PITCH <= 1.4, "the slot ceilings overhang too far per layer: add a start or raise the coils");
        c(coil_strain() < 0.02, `the coils twist ${(coil_strain() * 100).toFixed(1)}% at full press: add turns or lower the coils`);
        const [have, climb, flank] = return_budget();
        c(spring_rate() * P.PRELOAD > 1.5 * P.SIEVE_LOAD, "the spring cannot hold the full basket up at rest: raise PRELOAD");
        c(have >= 1.3 * climb, `the spring has ${have.toFixed(1)} N at the last tooth but the tongue needs ${climb.toFixed(1)} N to climb ` +
          `a ${flank.toFixed(0)} degree flank: raise PRELOAD or RACK_PITCH, or lower TONGUE_BITE`);
      }
    }
    // The rack and the tongue.
    c(P.TONGUE_BITE < P.RACK_DEPTH, "the tongue bites deeper than the teeth");
    c(P.TONGUE_L >= 6, "a tongue under 6 mm is too stiff to flex");
    c(P.TONGUE_T >= 2 * P.LINE - 0.01, "the tongue is thinner than two lines");
    const [at_nub, at_end] = tongue_bend();
    const strain = (1.5 * at_nub * P.TONGUE_T) / P.TONGUE_LEVER ** 2;
    c(strain < 0.02, `the tongue would strain ${(strain * 100).toFixed(1)}% per tooth: lengthen TONGUE_L or thin it`);
    c(P.TONGUE_FLEX >= at_end + 0.3, `the tongue end swings ${at_end.toFixed(2)} mm with the rod pushed to it, but its pocket ` +
      `has ${P.TONGUE_FLEX.toFixed(2)} mm: raise TONGUE_FLEX (and HUB_D) or lower TONGUE_BITE`);
    const pocket_x = P.ROD_SQ / 2 + P.ROD_PLAY + P.TONGUE_T + P.TONGUE_FLEX, pocket_y = P.TONGUE_W / 2 + 0.6;
    const hx = Math.sqrt(Math.max((P.HUB_D / 2) ** 2 - pocket_y ** 2, 0));
    c(hx - pocket_x >= 2 * P.LINE, "the hub wall outside the tongue's pocket is thinner than two lines: raise HUB_D");
    c(P.TONGUE_L + P.TONGUE_ROOT + 1 <= P.LID_TOP - P.HUB_LOW, "the tongue is longer than the hub: raise HUB_DOWN");
    c(P.TIP_Z > P.CARRIER_TOP + P.RACK_PITCH, "the tongue tip at rest is too close to the carrier block");
    c(P.RACK_Z0 + P.RACK_L < P.ROD_TOP - P.ROD_BOT - P.TOP_SOCKET - 1, "the rack runs into the socket of the knob or button");
    // The cup and its stops.
    c(P.TRAVEL > 2 * P.RACK_PITCH, "the cup travels less than two teeth");
    c(P.SKIRT_W >= 2 * P.LINE - 0.01, "the basket wall is thinner than two lines");
    c(P.RIB_LEAN <= 45, "the carrier ribs lean more than 45 degrees and would need supports");
    c(rib_joint() + P.ROD_D / 2 + 2 < P.CARRIER_TOP - P.COLLAR_T - P.CARRIER_D / 2,
      "the ribs meet too close under the stop collar: raise HOP_H or RIB_LEAN, or shorten STROKE");
    c(P.CARRIER_D < P.HUB_D - 1, "the stop collar is as wide as the lid hub it lands under");
    c(P.SIEVE_REST + P.SIEVE_T + P.SKIRT_H < P.HUB_BOT - 2, "the cup rim reaches the lid plug at rest");
  }

  function hex_points(r_max, pitch) {
    const pts = [], dy = (pitch * Math.sqrt(3)) / 2, rows = Math.trunc(r_max / dy) + 1, m = Math.trunc(r_max / pitch);
    for (let j = -rows; j <= rows; j++) {
      const y = j * dy, off = j % 2 ? pitch / 2 : 0;
      for (let i = -m - 2; i < m + 3; i++) {
        const x = i * pitch + off;
        if (Math.hypot(x, y) <= r_max) pts.push([x, y]);
      }
    }
    return pts;
  }
  function rack_profile() {
    const face = P.ROD_SQ / 2, n = P.RACK_TEETH, pts = [[face + 1, P.RACK_Z0]];
    for (let k = 0; k < n; k++) {
      const z = P.RACK_Z0 + k * P.RACK_PITCH;
      pts.push([face + 0.001, z], [face - P.RACK_DEPTH, z + P.RACK_PITCH / 2]);
    }
    pts.push([face + 0.001, P.RACK_Z0 + n * P.RACK_PITCH], [face + 1, P.RACK_Z0 + n * P.RACK_PITCH]);
    return pts;
  }

  function sector(r0, r1, a0, a1, h, z) {
    const k = 24, pts = [[0, 0]];
    for (let i = 0; i <= k; i++) {
      const a = rad(a0 + ((a1 - a0) * i) / k);
      pts.push([2 * r1 * Math.cos(a), 2 * r1 * Math.sin(a)]);
    }
    const wedge = Manifold.extrude(pf.poly(pts), h + 2).translate(0, 0, z - 1);
    const ring = r0 > 0 ? cyl(2 * r1, h, z).subtract(cyl(2 * r0, h + 2, z - 1)) : cyl(2 * r1, h, z);
    return ring.intersect(wedge);
  }

  function bayonet_grooves() {
    const ri = P.HOP_ID / 2, r1 = ri + P.LUG_D + 0.2, half = P.LUG_A / 2 + 2;
    return U(P.BAY_ANGLES.flatMap((a) => [
      sector(ri - 1, r1, a - half, a + half, P.GROOVE_FLOOR + P.GROOVE_H + 1, -1),
      sector(ri - 1, r1, a - half, a + P.TWIST + half, P.GROOVE_H, P.GROOVE_FLOOR)]));
  }
  function bayonet_bumps() {
    const ri = P.HOP_ID / 2, r1 = ri + P.LUG_D + 0.2, half = P.LUG_A / 2 + 2;
    return U(P.BAY_ANGLES.map((a) =>
      sector(ri - 0.01, r1 + 0.01, a + half + 1, a + half + 4, P.DETENT + 0.01, P.GROOVE_FLOOR - 0.01)));
  }
  function bayonet_lugs(r_in) {
    return U(P.BAY_ANGLES.map((a) => sector(r_in - 0.2, P.HOP_ID / 2 + P.LUG_D - 0.2,
      a + P.TWIST - P.LUG_A / 2, a + P.TWIST + P.LUG_A / 2, P.LUG_H, P.LOCK_Z))).translate(0, 0, -P.CAP_DROP);
  }

  function stencil(name) {
    let st = cyl(P.FLANGE_D, P.STENCIL_T, -P.STENCIL_T);
    const cuts = [];
    for (let k = 0; k < 18; k++) {
      const a = (2 * Math.PI * (k + 0.5)) / 18;
      cuts.push(cyl(2.0, P.STENCIL_T + 2, -P.STENCIL_T - 1, 16).translate((P.FLANGE_D / 2) * Math.cos(a), (P.FLANGE_D / 2) * Math.sin(a), 0));
    }
    st = st.subtract(U(cuts));
    if (P.EAR_L > 0) {
      const tip = P.FLANGE_D / 2 + P.EAR_L, rc = Math.min(7.0, P.EAR_W / 2, P.EAR_L - 1.0), h = P.STENCIL_T + P.EAR_H;
      const ears = [];
      for (const a of [0, 180]) {
        let ear = U([
          rect(tip - rc - P.FLANGE_D / 2 + 2, P.EAR_W, h, (P.FLANGE_D / 2 - 2 + tip - rc) / 2, 0, -P.STENCIL_T),
          P.EAR_W > 2 * rc ? rect(rc, P.EAR_W - 2 * rc, h, tip - rc / 2, 0, -P.STENCIL_T) : null,
          ...[-1, 1].map((y) => cyl(2 * rc, h, -P.STENCIL_T, 64).translate(tip - rc, y * (P.EAR_W / 2 - rc), 0))]);
        if (P.EAR_H > 0) ear = ear.subtract(rect(2 * P.EAR_IN, P.EAR_W + 2, h + 2, 0, 0, 0));
        ears.push(ear.rotate(0, 0, a));
      }
      st = U([st, ...ears]);
    }
    // The collar: a low guide ring, tall only at the two tabs.
    const ring = cyl(P.COLLAR_OD, P.COLLAR_H + 0.01, -0.01).subtract(cyl(P.COLLAR_ID, P.COLLAR_H + 2, -1));
    const low = Math.min(P.GUIDE_H, P.COLLAR_H);
    const tab = ring.intersect(rect(8, P.SNAP_TAB_W + P.SNAP_SLOT, P.COLLAR_H + 2, P.COLLAR_OD / 2 - 2, 0, -1));
    const ci = P.COLLAR_ID / 2;
    st = U([st, ring.intersect(cyl(P.COLLAR_OD + 2, low + 1, -1)), tab, tab.rotate(0, 0, 180),
      P.SNAP_ROOT > 0 ? pf.revolve([[ci - P.SNAP_ROOT, -0.01], [ci + 0.1, -0.01], [ci + 0.1, P.SNAP_ROOT]]) : null]);
    st = st.subtract(Manifold.extrude(stencil_cut(name), P.STENCIL_T + 2).translate(0, 0, -P.STENCIL_T - 1));
    // The bead, kept only on the two tabs, and the slots that free them.
    const rc = P.COLLAR_OD / 2, zc = P.SNAP_Z, b = P.SNAP_BEAD, f = P.SNAP_FLAT;
    const bead = pf.revolve([[rc - 0.2, zc - f / 2 - b - 0.2], [rc + b, zc - f / 2], [rc + b, zc + f / 2],
      [rc - 0.2, zc + f / 2 + b + 0.2]]);
    const half = deg((P.SNAP_TAB_W / 2 - 0.3) / rc), slot_z = 4 * P.LAYER + P.SNAP_SLOT / 2, w = P.COLLAR_W + 3;
    const beads = [], slots = [];
    for (const a of [0, 180]) {
      beads.push(bead.intersect(sector(rc - 1, rc + b + 1, a - half, a + half, 2 * b + f + 1, zc - b - f / 2 - 0.5)));
      for (const y of [-1, 1]) {
        const cy = (y * (P.SNAP_TAB_W + P.SNAP_SLOT)) / 2;
        slots.push(U([rect(w, P.SNAP_SLOT, P.COLLAR_H, rc - P.COLLAR_W / 2, cy, slot_z),
          Manifold.cylinder(w, P.SNAP_SLOT / 2, P.SNAP_SLOT / 2, 32, true).rotate(0, 90, 0).translate(rc - P.COLLAR_W / 2, cy, slot_z)])
          .rotate(0, 0, a));
      }
    }
    st = U([st, ...beads]).subtract(U(slots));
    return st.add(rect(P.KEY_W, P.KEY_D + 0.3, P.KEY_H + 0.01, 0, rc + P.KEY_D / 2 - 0.15, -0.01));  // The key at +Y.
  }

  function shell() {
    const zt = P.BODY_Z + P.HOP_H - P.CAP_DROP;
    const ri = P.HOP_ID / 2, ro = P.HOP_D / 2, rb = ri + P.BAY_WALL, rs = ri + P.BOT_WALL;
    const add = [cyl(P.HOP_D, zt),
      pf.revolve([[ro - 0.5, 0], [rs, 0], [rs, P.BOT_H], [ro - 0.5, P.BOT_H + rs - ro + 0.5]]),
      pf.revolve([[ro - 0.5, zt], [rb, zt], [rb, zt - P.BAY_H], [ro - 0.5, zt - P.BAY_H - rb + ro - 0.5]])];
    if (P.GRIP_RIBS > 0) {
      const rc = ro - P.GRIP_D / 2 + P.GRIP_PROUD, z1 = zt - P.BAY_H + 0.01;
      for (let k = 0; k < P.GRIP_RIBS; k++) {
        const a = (2 * Math.PI * (k + 0.5)) / P.GRIP_RIBS;
        add.push(cyl(P.GRIP_D, z1, 0, 24).translate(rc * Math.cos(a), rc * Math.sin(a), 0));
      }
    }
    let b = U(add).subtract(U([cyl(P.HOP_ID, zt + 2, -1), topFrame(bayonet_grooves(), zt)]));
    if (P.DETENT > 0) b = b.add(topFrame(bayonet_bumps(), zt));
    // The snap groove, the lead-in chamfer at the rim and the key slot at +Y.
    const zc = P.SNAP_Z, g = P.SNAP_BEAD, f = P.SNAP_FLAT + 0.28;
    return b.subtract(U([
      pf.revolve([[ri - 0.2, zc - f / 2 - g - 0.2], [ri + g, zc - f / 2], [ri + g, zc + f / 2], [ri - 0.2, zc + f / 2 + g + 0.2]]),
      pf.revolve([[ri - 0.2, -0.2], [ri + 0.6, -0.2], [ri - 0.2, 0.6]]),
      rect(P.KEY_W + 0.5, 4.0, P.KEY_H + 0.25 + 1, 0, P.COLLAR_OD / 2 + P.KEY_D + 0.25 - 2.0, -1)]));
  }

  function sieve_holes(r_max) {
    return hex_points(r_max, P.SIEVE_PITCH).filter(([x, y]) => Math.hypot(x, y) <= r_max - P.SIEVE_HOLE / 2 - P.LINE);
  }
  function holed_disc(d, pts) {
    let sk = C2(d / 2, 0, 0, 144);
    if (pts.length) sk = sk.subtract(U2(pts.map(([x, y]) => C2(P.SIEVE_HOLE / 2, x, y, 12))));
    return Manifold.extrude(sk, P.SIEVE_T);
  }
  function sieve(holes = true) {
    const r_out = P.SIEVE_D / 2, r_in = r_out - P.SKIRT_W, top = P.CARRIER_TOP - P.SIEVE_REST;
    const joint = rib_joint() - P.SIEVE_REST, tail = P.RIB_W / 2;
    const rib = xz([[r_in - P.RIB_D, P.SIEVE_T - 0.1], [r_in + 0.5, P.SIEVE_T - 0.1], [0.5, joint], [-tail, joint],
      [-tail, joint - (P.RIB_D - tail) / Math.tan(rad(P.RIB_LEAN))]], P.RIB_W);
    // The cone from the joint out to the rod's corners, cut to the rod's square, then the stem and the stop collar.
    const r0 = P.RIB_W / 2, r1 = P.ROD_D / 2, zc = joint - 0.3, stem_z = zc + r1 - r0 - 0.2, cr = P.CARRIER_D / 2;
    const cone = pf.revolve([[0, zc], [r0, zc], [r1, zc + r1 - r0], [0, zc + r1 - r0]]);
    return U([
      holed_disc(P.SIEVE_D, holes ? sieve_holes(r_in) : []),
      cyl(P.SIEVE_D, P.SKIRT_H + 0.1, P.SIEVE_T - 0.1).subtract(cyl(2 * r_in, P.SKIRT_H + 2, P.SIEVE_T - 1)),
      ...[0, 1, 2].map((k) => rib.rotate(0, 0, 90 + 120 * k)),
      cone.intersect(rect(P.ROD_SQ, P.ROD_SQ, r1 - r0 + 2, 0, 0, joint - 1.3)),
      rect(P.ROD_SQ, P.ROD_SQ, top - stem_z, 0, 0, stem_z),
      pf.revolve([[0, top - P.COLLAR_T - cr], [cr, top - P.COLLAR_T], [cr, top], [0, top]])]);
  }

  // The cross hole for the pin, along Y.
  const pinHole = (len, z) => Manifold.cylinder(len, P.PIN_D / 2, P.PIN_D / 2, 48, true).rotate(90, 0, 0).translate(0, 0, z);
  function rod(press = 0) {
    let r = rect(P.ROD_SQ, P.ROD_SQ, P.ROD_TOP - P.ROD_BOT).subtract(xz(rack_profile(), P.ROD_SQ + 2));
    if (P.PULL_KNOB) r = r.subtract(pinHole(P.ROD_SQ + 2, P.PIN_Z - P.ROD_BOT));
    return r.translate(0, 0, P.BODY_Z + P.ROD_BOT - press);
  }
  const cup = (press = 0) => sieve().translate(0, 0, P.BODY_Z + P.SIEVE_REST - press).add(rod(press));

  function tongue_solid() {
    const x_body = P.ROD_SQ / 2 + P.ROD_PLAY, reach_ = P.ROD_PLAY + P.TONGUE_BITE;
    const half = P.NUB_HALF;
    const finger = rect(P.TONGUE_T, P.TONGUE_W, P.TONGUE_L + 0.5, x_body + P.TONGUE_T / 2, 0, P.TIP_Z);
    const nub = xz([[x_body + 0.01, P.TIP_Z], [x_body - reach_, P.TIP_Z + half], [x_body + 0.01, P.TIP_Z + 2 * half]], P.TONGUE_W);
    const x_out = x_body + P.TONGUE_T, root = P.TIP_Z + P.TONGUE_L;
    const gusset = xz([[x_out - 0.01, root - P.ROOT_R], [x_out - 0.01, root + 0.01], [x_out + P.ROOT_R, root + 0.01]], P.TONGUE_W);
    return U([finger, nub, gusset]);
  }

  function lid(with_tongue = true) {
    const rb = P.HOP_ID / 2 + P.BAY_WALL, plug_od = P.HOP_ID - 2 * P.LID_FIT;
    let l = U([
      cyl(2 * rb, P.LID_T, P.HOP_H),
      cyl(plug_od, P.LID_PLUG, P.HUB_BOT).subtract(cyl(plug_od - 2 * 4 * P.LINE, P.LID_PLUG + 2, P.HUB_BOT - 1)),
      cyl(P.HUB_D, P.HUB_TOP - P.HUB_LOW, P.HUB_LOW, 64),
      topFrame(bayonet_lugs(plug_od / 2), P.HOP_H - P.CAP_DROP)]);
    const sq = P.ROD_SQ + 2 * P.ROD_PLAY;
    const x_in = P.ROD_SQ / 2 + P.ROD_PLAY - 0.01, x_out = P.ROD_SQ / 2 + P.ROD_PLAY + P.TONGUE_T + P.TONGUE_FLEX;
    const cuts = [
      P.PULL_KNOB ? null  // The spring seat. With the knob the lid top is flat, and the knob lands on it.
        : cyl(P.SEAT_D, P.SEAT_DEPTH + 1, P.LID_TOP - P.SEAT_DEPTH).subtract(cyl(P.HUB_D, P.SEAT_DEPTH + 3, P.LID_TOP - P.SEAT_DEPTH - 1, 64)),
      rect(sq, sq, P.HUB_TOP - P.HUB_LOW + 2, 0, 0, P.HUB_LOW - 1),
      rect(x_out - x_in, P.TONGUE_W + 1.2, P.TONGUE_L + 1.0, (x_in + x_out) / 2, 0, P.TIP_Z - 1.0)];
    if (P.POUR_ANGLE > 0) {
      const r0 = Math.max(P.BTN_D, P.HUB_D) / 2 + 1.0, r1 = P.HOP_ID / 2 - P.LID_FIT - 4 * P.LINE - 1.0;
      cuts.push(sector(r0, r1, 180 - P.POUR_ANGLE / 2, 180 + P.POUR_ANGLE / 2, P.LID_T + 2, P.HOP_H - 1));
    }
    l = l.subtract(U(cuts));
    if (with_tongue) l = l.add(tongue_solid());
    // The round on the smallest circle at the lid top: the top edge of the guide hub.
    if (P.LID_R > 0 && !P.PULL_KNOB) l = l.subtract(pf.roundTop(P.HUB_D / 2, P.LID_TOP, P.LID_R));
    const notches = [];
    for (let k = 0; k < 18; k++) {
      const a = (2 * Math.PI * (k + 0.5)) / 18;
      notches.push(cyl(2.0, P.LID_T + 2, P.HOP_H - 1, 16).translate(rb * Math.cos(a), rb * Math.sin(a), 0));
    }
    return l.subtract(U(notches)).translate(0, 0, P.BODY_Z);
  }

  function button(press = 0) {
    const sq = P.ROD_SQ + 2 * P.ROD_PRESS, top = P.BTN_CAV + P.BTN_TOP;
    let b = cyl(P.BTN_D, top).subtract(cyl(P.BTN_CAV_D, P.BTN_CAV + 1, -1));
    b = b.subtract(rect(sq, sq, P.SOCKET + 0.5, 0, 0, P.BTN_CAV - 0.5));
    b = b.subtract(pf.roundTop(P.BTN_D / 2, top, 2.0));
    b = b.subtract(Manifold.sphere(30, 256).translate(0, 0, top + 30 - 1.0));  // A shallow finger dimple.
    return b.translate(0, 0, P.BODY_Z + P.BTN_Z - press);
  }

  function knob(press = 0) {
    // One turned outline: the neck, the round where it meets the head, the round under the lip and the chamfer on top.
    const top = P.NECK_H + P.KNOB_HEAD, rn = P.NECK_D / 2, rk = P.KNOB_D / 2;
    const R = Math.min(1.5, P.KNOB_HEAD / 2 - 0.1), ch = Math.min(0.8, P.KNOB_HEAD / 4);
    const k = pf.revolve([[0, 0], [rn, 0], ...arcPts(R, 180, 90, rn + R, P.NECK_H - R, 16),
      ...arcPts(R, -90, 0, rk - R, P.NECK_H + R, 16), [rk, top - ch], [rk - ch, top], [0, top]]);
    const sq = P.ROD_SQ + 2 * P.KNOB_FIT;
    return k.subtract(U([rect(sq, sq, P.KNOB_SOCKET + 0.5, 0, 0, -0.5), pinHole(P.NECK_D + 2, P.KNOB_SOCKET / 2)]))
      .translate(0, 0, P.BODY_Z + P.BTN_Z - press);
  }

  function tube_spring(length = P.SPRING_L) {
    const slot = Math.max(0.3, P.TS_SLOT - (P.SPRING_L - length) / P.TS_GAPS);
    const coil = (length - 2 * P.TS_END - slot) / P.TS_GAPS - slot;
    const pitch = P.TS_STARTS * (coil + slot);
    const rm = (P.TS_OD + P.TS_ID) / 4, w = (P.TS_OD - P.TS_ID) / 2 + 2, z0 = P.TS_END + slot / 2;
    const H = P.TS_TURNS * pitch;
    // The rectangle swept up the helix, as a twisted extrusion of its slice, with a round end at each end.
    const sweep = pf.thread({ rRoot: rm - w / 2, P: pitch, x0: 0, x1: w, hw: () => slot / 2, zc0: 0, zc1: H });
    const ends = [0, H].map((z) => Manifold.cylinder(w, slot / 2, slot / 2, 32, true).rotate(0, 90, 0).translate(rm, 0, z));
    const cut = U([sweep, ...ends]).translate(0, 0, z0);
    const tube = cyl(P.TS_OD, length, 0, 96).subtract(cyl(P.TS_ID, length + 2, -1, 96));
    return tube.subtract(U(Array.from({ length: P.TS_STARTS }, (_, k) => cut.rotate(0, 0, (360 / P.TS_STARTS) * k))));
  }
  const spring = (press = 0) => tube_spring(P.SPRING_REST - press).translate(0, 0, P.BODY_Z + P.LID_TOP - P.SEAT_DEPTH);

  function device() {
    const c = cyl(P.CUP_D, P.CUP_H, -P.CUP_H).subtract(cyl(P.CUP_D - 6, P.CUP_H, -P.CUP_H + 4))
      .translate(0, 0, -P.STENCIL_T - 3.0);
    if (P.PRINT_SPRING || P.PULL_KNOB) return c;
    const z = P.BODY_Z + P.LID_TOP - P.SEAT_DEPTH;
    return c.add(cyl(P.SPRING_OD, P.SPRING_REST, z).subtract(cyl(P.SPRING_OD - 1.6, P.SPRING_REST + 2, z - 1)));
  }

  check_design();
  const parts = { stencil: stencil(STENCILS[P.STENCIL]), body: shell(), lid: lid(), cup: cup() }, printParts = {};
  if (P.PULL_KNOB) parts.knob = knob();
  else {
    parts.button = button();
    if (P.PRINT_SPRING) {
      parts.spring = spring();
      printParts.spring = tube_spring();  // The spring prints at its free length.
    }
  }
  return { parts, printParts, device: device(), printFlip: { lid: true, button: true, knob: true } };
}
