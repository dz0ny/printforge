"""Removable top clip for the mixer sleeve, made with smlibpy.

It pushes onto the top edge of the back plate and snaps into two rows of back vents from behind.
Its arm goes round the rear of the mixer, and its lip holds the raised jack section.
Its settings are the CLIP_ values in mixer_sleeve.py, and it uses the same frame: X runs down the slide, Y across, Z away from the wall.
Run `uv run top_clip.py` to write the STEP and the STL.
"""
import math

import mixer_sleeve as ms
from smlibpy import Plane, Polygon, RegularPolygon, X, Z, loft

FLAT = ms.VENT_HEX * math.sqrt(3) / 2
PITCH = FLAT + ms.VENT_WEB
ROW_X = ms.VENT_MARGIN + ms.VENT_HEX / 2 + PITCH * math.sqrt(3) / 2  # Centre of the second row of vents.
ROW_Y = ms.WALL + ms.FILLET + ms.VENT_MARGIN + FLAT / 2 + PITCH / 2
STUDS = [(ROW_X, ROW_Y + (ms.CLIP_HEX_FIRST + i) * PITCH) for i in range(ms.CLIP_HEXES)]
ROW2_X = ROW_X + PITCH * math.sqrt(3) / 2 if ms.CLIP_ROWS > 1 and ms.CLIP_HEXES > 1 else ROW_X
MORE = [(ROW2_X, y + PITCH / 2) for _, y in STUDS[:-1]] if ROW2_X > ROW_X else []  # Studs between them, one row down.
Y0 = STUDS[0][1] - FLAT / 2 - ms.CLIP_SIDE
Y1 = STUDS[-1][1] + FLAT / 2 + ms.CLIP_SIDE
X_IN = ms.LEN - ms.CLEAR - ms.MIX_D - ms.CLIP_PLAY_X  # Inner face of the arm.
X_OUT = X_IN - ms.CLIP_ARM
Z_LIP = ms.BASE + ms.MIX_REAR_H + ms.CLIP_PLAY_Z     # Underside of the lip.
Z_TOP = Z_LIP + ms.CLIP_LIP_T
Z_BACK = -ms.CLIP_GRIP_GAP                           # Front face of the springy tongue.
Z_JAW = ms.BASE + ms.CLIP_GRIP_GAP
X_TIP = ROW2_X + ms.VENT_HEX / 2 + 1.5        # End of the springy tongue.
TONGUE = ROW_X - ms.VENT_HEX / 2 + 0.5       # Springy length, from the edge of the plate to the first studs.


def bend_strain(n=400):
    """Return the highest strain in the springy tongue while the studs ride over the plate.

    It is a tapered beam, held at the edge of the plate and pushed back at the first row of studs, the worst case:
    the second row bends a longer beam.
    """
    h = [ms.CLIP_SPRING_ROOT + (ms.CLIP_SPRING - ms.CLIP_SPRING_ROOT) * (i + 0.5) / n for i in range(n)]
    arm = [TONGUE * (1 - (i + 0.5) / n) for i in range(n)]
    give = sum(12 * a * a / t ** 3 for a, t in zip(arm, h)) * TONGUE / n  # Movement per force, for E x width = 1.
    return max(6 * a / t ** 2 for a, t in zip(arm, h)) * (ms.CLIP_STUD_H + ms.CLIP_GRIP_GAP) / give


def build():
    vents = ms.hex_grid(ms.VENT_MARGIN, ms.LEN - ms.VENT_MARGIN, ms.WALL + ms.FILLET + ms.VENT_MARGIN,
                        ms.OUT_D - ms.WALL - ms.FILLET - ms.VENT_MARGIN,
                        [(x, y, ms.PAD_R) for x, y in ms.hole_points()])
    for s in STUDS + MORE:
        assert any(math.dist(s, v) < 0.01 for v in vents), f"there is no vent at {s}"
    assert ms.CLIP_JAW + ms.CLIP_GRIP_GAP <= ms.FOOT_H - 0.5, "the front tongue does not fit under the mixer"
    strain = bend_strain()
    assert strain < 0.015, f"the springy tongue would bend {strain:.1%}, over 1.5%"

    zb, zr = Z_BACK - ms.CLIP_SPRING, Z_BACK - ms.CLIP_SPRING_ROOT
    x_root = X_IN - ms.CLIP_ARM_ROOT
    prof = [(x_root, zr), (0, zr), (TONGUE, zb), (X_TIP, zb), (X_TIP, Z_BACK), (-0.3, Z_BACK), (-0.3, Z_JAW),
            (ms.CLIP_JAW_L, Z_JAW), (ms.CLIP_JAW_L, Z_JAW + ms.CLIP_JAW), (X_IN, Z_JAW + ms.CLIP_JAW), (X_IN, Z_LIP), (X_IN + ms.CLIP_LIP, Z_LIP),
            (X_IN + ms.CLIP_LIP, Z_TOP - 0.8), (X_OUT, Z_TOP)]
    part = Polygon(prof).on(Plane.XZ).extrude(-(Y1 - Y0)).translate(0, Y0, 0)

    def along_y(*pts):
        """Return the edges along Y that go through the given (x, z) points."""
        return [e for e in part.edges() if abs(e.point_at(0).y - e.point_at(1).y) > 1
                and any(abs(e.center().x - x) < 0.01 and abs(e.center().z - z) < 0.01 for x, z in pts)]

    part = part.fillet(along_y((x_root, zr)), ms.CLIP_BACK_R)
    part = part.fillet(along_y((X_OUT, Z_TOP)), ms.CLIP_TOP_R)
    part = part.fillet(along_y((X_IN + ms.CLIP_LIP, Z_TOP - 0.8), (X_IN + ms.CLIP_LIP, Z_LIP)), ms.CLIP_ROUND)
    part = part.fillet(along_y((X_IN, Z_LIP), (X_IN, Z_JAW + ms.CLIP_JAW)), 2.0)  # Inside corners, against cracks.
    # Lead-ins at the mouth, so the clip finds the edge of the plate.
    part = part.chamfer(along_y((X_TIP, Z_BACK), (ms.CLIP_JAW_L, Z_JAW), (ms.CLIP_JAW_L, Z_JAW + ms.CLIP_JAW)), 0.5)

    sides = [e for e in part.edges() if any(all(abs(e.point_at(u).y - y) < 0.01 for u in (0, 0.5, 1)) for y in (Y0, Y1))]
    part = part.chamfer(sides, ms.CLIP_EDGE)

    # Cut the corners at 45 degrees, which also prints without supports on the side that lies down.
    for y, s in ((Y0, 1), (Y1, -1)):
        for x, z0, z1 in ((X_TIP, zr - 1, Z_BACK + 0.1), (ms.CLIP_JAW_L, Z_JAW - 0.1, Z_JAW + ms.CLIP_JAW + 0.1),
                          (X_IN + ms.CLIP_LIP, Z_LIP - 0.1, Z_TOP + 1)):
            tip = [(x - ms.CLIP_TIP_CORNER - 1, y - s), (x + 1, y - s), (x + 1, y + s * (ms.CLIP_TIP_CORNER + 1))]
            part -= Polygon(tip).extrude(z1 - z0).translate(0, 0, z0)

    if ms.CLIP_MARK > 0:
        # Hexes like the vents, in the back of the arm, with a corner up when the clip lies on its side.
        lean = math.atan2(ms.CLIP_ARM_ROOT - ms.CLIP_ARM, Z_TOP - zr)
        z = (zr + ms.CLIP_BACK_R + Z_TOP - ms.CLIP_TOP_R) / 2
        x = x_root + (z - zr) * math.tan(lean)
        out = (-math.cos(lean), 0, math.sin(lean))
        for _, y in STUDS:
            plane = Plane(origin=(x, y, z), x_dir=(0, 1, 0), z_dir=out)
            part -= RegularPolygon(FLAT / 2, 6).on(plane.offset(-ms.CLIP_MARK)).extrude(ms.CLIP_MARK + 2)

    # Each stud is a hex with 45 degree sides, so it snaps in and out and prints without supports.
    r = ms.VENT_HEX / 2 - ms.CLIP_STUD_GAP * 2 / math.sqrt(3)
    root = 0.5
    for x, y in STUDS + MORE:
        def ring(z, inset):
            return RegularPolygon(r - inset * 2 / math.sqrt(3), 6).translate(x, y, 0).on(Plane.XY.offset(z))
        part += RegularPolygon(r, 6).translate(x, y, 0).on(Plane.XY.offset(Z_BACK - root)).extrude(root)
        part += loft([ring(Z_BACK, 0), ring(Z_BACK + ms.CLIP_STUD_H, ms.CLIP_STUD_H)])
    return part


device = ms.device  # The checker looks for overlap with the mixer.


def printed(part):
    """Return the clip lying on its side, so the layers run along the arm and the springy tongue."""
    p = part.rotate(X, 90)
    low = p.bbox().min
    return p.translate(-low.x, -low.y, -low.z)


if __name__ == "__main__":
    from smlibpy import export_step, export_stl

    clip = build()
    assert clip.is_valid() and len(clip.solids()) == 1, "the clip is not one valid solid"
    sleeve = ms.build()
    for name, other in (("sleeve", sleeve), ("mixer", device())):
        shared = clip & other
        vol = float(getattr(shared, "volume", 0) or 0)
        print(f"overlap with the {name}: {vol:.2f} mm3")
        assert vol < 0.5, f"the clip runs into the {name}"
    size = printed(clip).bbox().size
    print(f"print size {size.x:.1f} x {size.y:.1f} x {size.z:.1f} mm, volume {clip.volume / 1000:.1f} cm3")
    print(f"bends {bend_strain():.1%}, needs {-Z_BACK + max(ms.CLIP_SPRING + ms.CLIP_STUD_H + ms.CLIP_GRIP_GAP, ms.CLIP_SPRING_ROOT):.1f} mm free behind the plate, down to {X_TIP:.0f} mm from its top edge")
    print(f"clip spans y {Y0:.1f} to {Y1:.1f}, studs at {[tuple(round(c, 1) for c in s) for s in STUDS + MORE]}")
    export_step(clip, "top_clip.step")
    export_stl(printed(clip), "top_clip.stl", tolerance=0.02)
    import io
    import sys
    if "--views" in sys.argv:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
        from smlibpy import render
        mid = STUDS[len(STUDS) // 2][1]
        sec = {"origin": (0, mid, 0), "normal": (0, -1, 0)}
        panels = [("Clip", clip, dict(view="iso")),
                  ("Clip in the sleeve", [sleeve, clip], dict(view="iso")),
                  ("Cut through the middle stud, with the mixer", [sleeve, clip, device()],
                   dict(view="front", section=sec, zoom=3.2, look_at=(18, mid, 20))),
                  ("Clip from the other side", clip.rotate(Z, 180), dict(view="iso"))]
        fig, axs = plt.subplots(2, 2, figsize=(18, 13))
        for ax, (title, shape, opts) in zip(axs.flat, panels):
            pic = render(shape, size=(1100, 800), **opts)
            ax.imshow(plt.imread(io.BytesIO(bytes(pic)), format="png"))
            ax.set_title(title)
            ax.axis("off")
        plt.tight_layout()
        plt.savefig("views/top_clip.png", dpi=80)
