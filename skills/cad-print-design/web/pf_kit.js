// pf_kit: smlibpy-style helpers on manifold-3d, for browser ports of printforge models.
// pfKit(M) takes the set-up manifold module and returns the helpers a model's JS uses.
// Every size is in mm and Z is up, as in the smlibpy model it mirrors.
function pfKit(M) {
  const { Manifold, CrossSection } = M;
  const SEG = 144; // Segments round a full circle, about 0.05 mm chord error at r = 37.
  const pf = { M, Manifold, CrossSection, font: null };

  // A failed design rule, shown in the page's build log like an assert in the model.
  pf.check = (ok, msg) => { if (!ok) throw new Error(msg); };

  // revolve_profile: a closed (r, z) outline turned about Z.
  pf.revolve = (pts) => Manifold.revolve(CrossSection.ofPolygons([pts.map(([r, z]) => [r, z])], "NonZero"), SEG);

  // cyl(r, h, z): a cylinder standing on z.
  pf.cyl = (r, h, z = 0, seg = SEG) => Manifold.cylinder(h, r, r, seg).translate(0, 0, z);
  pf.cone = (r0, r1, h, z = 0, seg = 48) => Manifold.cylinder(h, r0, r1, seg).translate(0, 0, z);
  pf.sphere = (r, seg = 32) => Manifold.sphere(r, seg);

  pf.union = (list) => Manifold.union(list.filter(Boolean));

  // taper: a convex outline extruded h up and scaled by s at the top, about the origin, as the
  // hull of both ends. (Manifold.extrude with scaleTop came out a third short in 3.5.5.)
  pf.taper = (pts, h, s) => Manifold.hull([
    ...pts.map(([x, y]) => [x, y, 0]), ...pts.map(([x, y]) => [x * s, y * s, h])]);
  pf.poly = (pts) => CrossSection.ofPolygons([pts], "NonZero");  // Either winding.

  // thread: a tooth on root radius rRoot, swept up a right-hand helix of pitch P whose tooth
  // centre is at angle 360 * z / P at every height z, so all threads of a model share one phase.
  // hw(x) gives the tooth's axial half width x mm outward from the root, for x0 <= x <= x1.
  // A helical sweep sliced across Z is the same region at every height, turned with the helix,
  // so the thread is that region extruded with a twist: exact, and robust in manifold.
  pf.thread = ({ rRoot, P, x0, x1, hw, zc0, zc1 }) => {
    // Where the tooth is wider than the pitch it fills the whole ring: start past that radius.
    const full = (x) => 2 * hw(x) >= P - 0.02;
    let xa = x0;
    while (xa < x1 && full(xa)) xa += 0.01;
    const n = 12, pts = [];
    const ang = (x) => (hw(x) / P) * 2 * Math.PI;
    for (let i = 0; i <= n; i++) {                       // Up the +angle flank.
      const x = xa + ((x1 - xa) * i) / n, r = rRoot + x, a = ang(x);
      pts.push([r * Math.cos(a), r * Math.sin(a)]);
    }
    const outer = rRoot + x1, aOut = ang(x1), m = Math.max(2, Math.ceil(aOut / 0.05));
    for (let i = 1; i < m; i++) {                        // Across the crest.
      const a = aOut - (2 * aOut * i) / m;
      pts.push([outer * Math.cos(a), outer * Math.sin(a)]);
    }
    for (let i = n; i >= 0; i--) {                       // Down the -angle flank.
      const x = xa + ((x1 - xa) * i) / n, r = rRoot + x, a = -ang(x);
      pts.push([r * Math.cos(a), r * Math.sin(a)]);
    }
    const inner = rRoot + xa, aIn = ang(xa), k = Math.max(2, Math.ceil(aIn / 0.05));
    for (let i = 1; i < k; i++) {                        // Back along the root.
      const a = -aIn + (2 * aIn * i) / k;
      pts.push([inner * Math.cos(a), inner * Math.sin(a)]);
    }
    const h = zc1 - zc0, turns = (h / P) * 360;
    const div = Math.max(1, Math.ceil((h / P) * 72));
    return Manifold.extrude(pf.poly(pts), h, div, turns)
      .rotate(0, 0, (360 * zc0) / P)
      .translate(0, 0, zc0);
  };

  // Text: lettering as a CrossSection in XY, capital height `size`, like smlibpy's Text
  // (Lato Regular by default). pf.font is an opentype.js Font the page loads before building.
  pf.text = (str, size) => {
    const f = pf.font;
    pf.check(f, "the lettering font is not loaded");
    const cap = (f.tables.os2 && f.tables.os2.sCapHeight) || f.unitsPerEm * 0.7;
    const em = (size * f.unitsPerEm) / cap;
    const path = f.getPath(str, 0, 0, em);
    const contours = [];
    let cur = null, last = [0, 0];
    const add = (x, y) => { cur.push([x, -y]); last = [x, y]; };
    for (const c of path.commands) {
      if (c.type === "M") { cur = []; contours.push(cur); add(c.x, c.y); }
      else if (c.type === "L") add(c.x, c.y);
      else if (c.type === "Q") {
        const [x0, y0] = last;
        for (let t = 1; t <= 8; t++) {
          const s = t / 8, u = 1 - s;
          add(u * u * x0 + 2 * u * s * c.x1 + s * s * c.x, u * u * y0 + 2 * u * s * c.y1 + s * s * c.y);
        }
      } else if (c.type === "C") {
        const [x0, y0] = last;
        for (let t = 1; t <= 10; t++) {
          const s = t / 10, u = 1 - s;
          add(u * u * u * x0 + 3 * u * u * s * c.x1 + 3 * u * s * s * c.x2 + s * s * s * c.x,
              u * u * u * y0 + 3 * u * u * s * c.y1 + 3 * u * s * s * c.y2 + s * s * s * c.y);
        }
      }
    }
    const cs = CrossSection.ofPolygons(contours.filter((c) => c.length > 2), "NonZero");
    const b = cs.bounds();
    return { cs, min: b.min, max: b.max };
  };

  // wrap: bend a part made flat in XY (z outward) round the Z axis onto radius r, centred on
  // the -Y side at height zMid, reading left to right from outside. It refines first, so
  // straight edges follow the curve.
  pf.wrap = (part, r, xMid, yMid, zMid) =>
    part.refineToLength(0.8).warp((v) => {
      const t = (v[0] - xMid) / r, rr = r + v[2];
      const y = v[1];
      v[0] = rr * Math.sin(t);
      v[1] = -rr * Math.cos(t);
      v[2] = y - yMid + zMid;
    });

  // A circular arc through three points in XY, sampled as n + 1 points.
  pf.arc3 = (a, b, c, n = 24) => {
    const d = 2 * (a[0] * (b[1] - c[1]) + b[0] * (c[1] - a[1]) + c[0] * (a[1] - b[1]));
    if (Math.abs(d) < 1e-9) return [a, c];
    const s = (p) => p[0] * p[0] + p[1] * p[1];
    const ux = (s(a) * (b[1] - c[1]) + s(b) * (c[1] - a[1]) + s(c) * (a[1] - b[1])) / d;
    const uy = (s(a) * (c[0] - b[0]) + s(b) * (a[0] - c[0]) + s(c) * (b[0] - a[0])) / d;
    const ang = (p) => Math.atan2(p[1] - uy, p[0] - ux);
    let a0 = ang(a), a1 = ang(b), a2 = ang(c);
    const norm = (x) => ((x % (2 * Math.PI)) + 2 * Math.PI) % (2 * Math.PI);
    let sweep = norm(a2 - a0);
    if (norm(a1 - a0) > sweep) sweep -= 2 * Math.PI;   // Go the way that passes through b.
    const R = Math.hypot(a[0] - ux, a[1] - uy), out = [];
    for (let i = 0; i <= n; i++) {
      const t = a0 + (sweep * i) / n;
      out.push([ux + R * Math.cos(t), uy + R * Math.sin(t)]);
    }
    return out;
  };

  // stroke: a polyline thickened to width w with square ends, like smlibpy's Stroke.
  pf.stroke = (pts, w) => {
    const left = [], right = [];
    for (let i = 0; i < pts.length; i++) {
      const p = pts[Math.max(0, i - 1)], q = pts[Math.min(pts.length - 1, i + 1)];
      let dx = q[0] - p[0], dy = q[1] - p[1];
      const l = Math.hypot(dx, dy) || 1;
      dx /= l; dy /= l;
      left.push([pts[i][0] - (dy * w) / 2, pts[i][1] + (dx * w) / 2]);
      right.push([pts[i][0] + (dy * w) / 2, pts[i][1] - (dx * w) / 2]);
    }
    return CrossSection.ofPolygons([left.concat(right.reverse())], "NonZero");
  };

  // strokeRound: like smlibpy's default Stroke, with round ends and round corners.
  pf.strokeRound = (pts, w, seg = 32) => CrossSection.union([
    ...pts.slice(1).map((q, i) => pf.stroke([pts[i], q], w)),
    ...pts.map(([x, y]) => CrossSection.circle(w / 2, seg).translate([x, y]))]);

  // corner: the 2D region to cut away for a round of radius R on a 90 degree convex corner at
  // (px, py), where the material lies toward -sx in x and toward -sy in y (sx, sy = +1 or -1).
  pf.corner = (px, py, sx, sy, R, n = 16) => {
    const e = 0.02, cx = px - sx * R, cy = py - sy * R;
    const pts = [[px + sx * e, py + sy * e], [px + sx * e, cy]];
    for (let i = 0; i <= n; i++) {
      const a = (Math.PI / 2) * (i / n);
      pts.push([cx + sx * R * Math.cos(a), cy + sy * R * Math.sin(a)]);
    }
    pts.push([cx, py + sy * e]);
    return pts;
  };

  // roundTop: the ring to cut away for a fillet of radius R on the convex top edge of a round
  // part, a circle of radius rc at height zc, as smlibpy's fillet leaves it.
  pf.roundTop = (rc, zc, R) => pf.revolve(pf.corner(rc, zc, 1, 1, R));

  // loft: a solid from two closed loops of 3D points of the same length, joined point to point
  // by straight lines, like smlibpy's stitch of ruled faces between paired edges. Sample each
  // pair of edges with the same count, so the faces do not twist. The end caps must be convex.
  pf.loft = (a, b) => {
    const n = a.length, v = new Float32Array(6 * n), t = [];
    a.concat(b).forEach((p, i) => v.set(p, 3 * i));
    for (let i = 0; i < n; i++) {
      const j = (i + 1) % n;
      t.push(i, j, n + j, i, n + j, n + i);
    }
    for (let i = 1; i + 1 < n; i++) t.push(0, i + 1, i, n, n + i, n + i + 1);
    let vol = 0;                                         // Signed volume, to face the triangles out.
    for (let k = 0; k < t.length; k += 3) {
      const [p, q, r] = [t[k], t[k + 1], t[k + 2]].map((i) => [v[3 * i], v[3 * i + 1], v[3 * i + 2]]);
      vol += p[0] * (q[1] * r[2] - q[2] * r[1]) - p[1] * (q[0] * r[2] - q[2] * r[0]) + p[2] * (q[0] * r[1] - q[1] * r[0]);
    }
    if (vol < 0) for (let k = 0; k < t.length; k += 3) [t[k + 1], t[k + 2]] = [t[k + 2], t[k + 1]];
    return new Manifold(new M.Mesh({ numProp: 3, vertProperties: v, triVerts: new Uint32Array(t) }));
  };

  // roundEdge: the solid to cut away for a fillet of radius R on a straight convex edge from A to
  // B, where n1 and n2 are the outward normals of the two faces that meet there (any angle).
  pf.roundEdge = (A, B, n1, n2, R, n = 24) => {
    const sub = (a, b) => a.map((v, i) => v - b[i]), dot = (a, b) => a[0] * b[0] + a[1] * b[1] + a[2] * b[2];
    const unit = (a) => { const l = Math.hypot(...a); return a.map((v) => v / l); };
    const cross = (a, b) => [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]];
    const e1 = unit(n1), L = Math.hypot(...sub(B, A));
    const c = dot(e1, unit(n2)), e2 = unit(n2.map((v, i) => unit(n2)[i] - c * e1[i])), s = dot(unit(n2), e2);
    const cy = (-R * (1 - c)) / s, ang = Math.atan2(s, c), e = 0.02;
    const pts = [[e * (1 + c), e * s], [e, cy], [0, cy]];
    for (let i = 1; i < n; i++) {
      const a = (ang * i) / n;
      pts.push([-R + R * Math.cos(a), cy + R * Math.sin(a)]);
    }
    const t2 = [-R + R * c, cy + R * s];
    pts.push(t2, [t2[0] + e * c, t2[1] + e * s]);
    let d = unit(sub(B, A)), o = A;
    if (dot(cross(e1, e2), d) < 0) { d = d.map((v) => -v); o = B; }  // Keep the frame right-handed.
    return Manifold.extrude(pf.poly(pts), L).transform([...e1, 0, ...e2, 0, ...d, 0, ...o, 1]);
  };

  // xz: an outline drawn in (x, z), as on smlibpy's Plane.XZ, extruded w across Y from y0.
  // Either takes a point list or a CrossSection.
  const cs2 = (pts) => (Array.isArray(pts) ? pf.poly(pts) : pts);
  pf.xz = (pts, w, y0 = -w / 2) => Manifold.extrude(cs2(pts), w).rotate(90, 0, 0).translate(0, y0 + w, 0);
  // yz: an outline drawn in (y, z), as on Plane.YZ, extruded w along X from x0.
  pf.yz = (pts, w, x0 = 0) => Manifold.extrude(cs2(pts), w).rotate(90, 0, 0).rotate(0, 0, 90).translate(x0, 0, 0);

  // forPrint: turn a part into its print orientation and stand it on the bed at the origin.
  // flip is true for upside down, or [rx, ry, rz] in degrees, as smlibpy's rotate about X, Y, Z.
  pf.forPrint = (p, flip) => {
    if (Array.isArray(flip)) p = p.rotate(...flip);
    else if (flip) p = p.rotate(180, 0, 0);
    const b = p.boundingBox();
    return p.translate(-b.min[0], -b.min[1], -b.min[2]);
  };

  return pf;
}
