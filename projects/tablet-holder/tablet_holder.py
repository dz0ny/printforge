"""Flat holder for the kickstand of a Lenovo Yoga Tablet 2 Pro 1380F, made with smlibpy.

The kickstand lies flat and slides in from the front, under the side lips and the corner hoods.
A springy tab clicks up through the kickstand's hole, and its hook reaches over the hole's rear edge.
X runs left to right seen from behind the tablet, Y runs from the front to the rear, Z points up.
The part prints standing on its front edge, so nothing needs supports.
Run `uv run tablet_holder.py` for the STEP, the STL and labels.json, or add `--serve` for the configurator.
"""
import json
import sys
from pathlib import Path

from smlibpy import (Align, Box, Cylinder, Plane, Polygon, Rectangle, X, Y, Z, export_step, export_stl)

# 📱 Kickstand size in mm. All measured except the corner radius, which is estimated from photos.
KS_W = 215.0         # Kickstand width, left to right, measured. [120:235].
KS_T = 1.35          # Metal thickness at the free edge, measured. [0.6:4].
KS_FLAT = 40.3       # Length of the flat part, from the free edge to where the curve starts, measured. [35:90].
KS_R = 5.0           # Corner radius of the free edge. [0:15].

# 🕳️ Hole in the kickstand. All measured except the corner radius, which is estimated from photos.
HOLE_W = 32.0        # Hole width, left to right, measured. [15:60].
HOLE_L = 33.9        # Hole length, from the free edge toward the hinge, measured. [20:60].
HOLE_R = 6.0         # Corner radius of the hole. [1:14].
HOLE_EDGE = 8.15     # Metal between the hole and the free edge, measured. [4:30].
HOLE_LEFT = 92.0     # Metal between the hole and the left side, seen from behind, measured. [20:180].

# 🖨️ Printer. The part prints standing on its front edge.
NOZZLE = 0.4
LINE = 0.45          # Line width, about 1.1 x the nozzle.
LAYER = 0.2

# ↔️ Fits.
SIDE_FIT = 0.5       # Gap between the kickstand and each side wall. [0.2:1.5].
TOP_FIT = 0.3        # Gap between the metal and the lips above it. [0.1:1].
HOLE_FIT = 0.4       # Gap between the clamp and each side of the hole. [0.2:1.5].

# 🧱 Tray.
WALL = 7 * LINE      # Side walls and rear wall.
LIP = 3.5            # Reach of the side lips over the metal. [2:8].
LIP_T = 2.0          # Thickness of the lips and the corner hoods.
HOOD = 20.0          # Length of the triangular hoods over the two rear corners. [12:50].
FLARE = 1.5          # Widening of the side walls at the front, so the kickstand finds its way in.

# 🪝 Clamp in the hole: a springy tongue with a hook.
TONGUE_T = 1.2       # Tongue thickness. Thicker clicks harder. [1.2:2.6].
HOOK = 1.8           # Reach of the hook over the rear edge of the hole. [1:4].
HOOK_T = 1.2         # Thickness of the hook above the metal.
RAMP = 10.0          # Length of the clamp, whose sloped front lets the metal push it down.
ROOT = 3.0           # Solid strip at the front edge that the tongue grows from.
SLIT = 0.8           # Gap around the tongue.
CLAMP_R = 9.0        # Corner radius of the clamp, larger than the hole's, which is not measured. [1:14].
WEDGE = (0.05, 0.3)  # Gap under the hook at its root and at its tip, so pulling forward clamps the metal.

# Derived sizes. The configurator does not show these lines.
OVER = HOOK + 0.7                              # Extra travel to the rear that lets the hook pop up.
PRESS = KS_T + WEDGE[1] + HOOK_T + 0.2         # How far the clamp goes down to let the metal pass.
FLOOR = TONGUE_T + PRESS + 0.3                 # Floor thickness, with room below the tongue.
SLOT = KS_T + TOP_FIT                          # Height of the gap that takes the metal.
HGT = FLOOR + SLOT + LIP_T
IN_W = KS_W + 2 * SIDE_FIT
OUT_W = IN_W + 2 * WALL
FREE_Y = KS_FLAT - OVER - 0.5                  # Free edge at rest. The front stays clear of the curve.
STOP_Y = FREE_Y + OVER                         # Inner face of the rear wall.
DEPTH = STOP_Y + WALL
CATCH_Y = FREE_Y - HOLE_EDGE                   # Rear edge of the hole at rest.
HOLE_X = -KS_W / 2 + HOLE_LEFT + HOLE_W / 2    # Middle of the hole.
BOSS_Y = CATCH_Y - 0.2                         # Rear face of the clamp.
TOP_Z = FLOOR + KS_T + WEDGE[1] + HOOK_T       # Top of the hook.
TONGUE_W = HOLE_W + 2.0
FREE_L = BOSS_Y - RAMP - ROOT                  # Length of the tongue that bends.


def strain():
    """Return the bending strain at the tongue's root, in percent, with the clamp pressed fully down.

    The first FREE_L mm bend, and the clamp behind them counts as rigid.
    """
    a, b = FREE_L, RAMP
    return 100 * TONGUE_T / 2 * (a + b) * PRESS / (a**3 / 3 + a * a * b + a * b * b)


def check_design():
    """Check the design rules. The configurator shows a failed rule in its build log."""
    assert WALL >= 2 * LINE, "a wall is thinner than two lines"
    assert HOLE_L >= RAMP + OVER + 1, "the hole is too short for the clamp: lower RAMP"
    assert HOLE_EDGE > HOOK + 1, "the metal behind the hole is too narrow for the hook: lower HOOK"
    assert FREE_L >= 12, "the tongue is too short to bend: the flat part is too short for this clamp"
    assert strain() < 1.0, f"the tongue bends {strain():.2f} %, over the 1 % limit for PETG across layers"
    assert HOLE_LEFT > LIP + 5 and KS_W - HOLE_LEFT - HOLE_W > LIP + 5, "the hole is under a side lip"
    assert OUT_W <= 250, "the holder is wider than the bed"


def block(x0, x1, y0, y1, z0, z1):
    """Return a box between two corners."""
    return Box(x1 - x0, y1 - y0, z1 - z0, align=(Align.MIN, Align.MIN, Align.MIN)).translate(x0, y0, z0)


def side_profile(pts, x0, x1):
    """Extrude an outline of (y, z) points along X, from x0 to x1."""
    return Polygon(pts).on(Plane.YZ).extrude(x1 - x0).translate(x0, 0, 0)


def hole_plug(z0, z1, gap, r, dy=0.0):
    """Return the hole of the kickstand at rest as a solid, smaller by gap on each side, with corner radius r."""
    plug = Rectangle(HOLE_W - 2 * gap, HOLE_L - 2 * gap, fillet=r).extrude(z1 - z0)
    return plug.translate(HOLE_X, CATCH_Y - HOLE_L / 2 + dy, z0)


def clamp():
    """Return the clamp on the tongue: a ramped block that fits the hole, with a hook to the rear."""
    x0, x1 = HOLE_X - HOLE_W / 2 - 1, HOLE_X + HOLE_W / 2 + 1
    y0, lap = BOSS_Y - RAMP, 0.4
    full = side_profile([(y0, FLOOR - lap), (y0, FLOOR), (BOSS_Y - 4, TOP_Z), (BOSS_Y, TOP_Z),
                         (BOSS_Y, FLOOR - lap)], x0, x1)
    body = full & hole_plug(FLOOR - 1, TOP_Z + 1, HOLE_FIT, CLAMP_R, dy=HOLE_FIT - 0.2)
    top = side_profile([(BOSS_Y - 4, FLOOR + KS_T + WEDGE[0]), (BOSS_Y - 4, TOP_Z), (BOSS_Y + HOOK, TOP_Z),
                        (BOSS_Y + HOOK, FLOOR + KS_T + WEDGE[1]), (BOSS_Y, FLOOR + KS_T + WEDGE[0])], x0, x1)
    return body + (top & hole_plug(FLOOR, TOP_Z + 1, HOLE_FIT, CLAMP_R, dy=HOLE_FIT - 0.2 + HOOK))


def build():
    check_design()
    w, i = OUT_W / 2, IN_W / 2
    part = block(-w, w, 0, DEPTH, 0, HGT)
    part = part.fillet([e for e in part.edges().parallel_to(Z) if e.center().y > DEPTH - 1], 4.0)
    # The slot for the metal, then the opening above it, which leaves the side lips and the corner hoods.
    part -= block(-i, i, -1, STOP_Y, FLOOR, FLOOR + SLOT)
    e = i - LIP
    part -= Polygon([(-e, -1), (e, -1), (e, STOP_Y - HOOD), (e - HOOD, STOP_Y), (e - HOOD, DEPTH + 1),
                     (-e + HOOD, DEPTH + 1), (-e + HOOD, STOP_Y), (-e, STOP_Y - HOOD)]).extrude(
                         HGT).translate(0, 0, FLOOR + SLOT)
    # Between the hoods the rear wall slopes at 45 degrees, because it hangs over in the print.
    part -= side_profile([(STOP_Y - 0.1, FLOOR), (STOP_Y, FLOOR), (STOP_Y + SLOT, FLOOR + SLOT),
                          (STOP_Y + SLOT, FLOOR + SLOT + 1), (STOP_Y - 0.1, FLOOR + SLOT + 1)], -e + HOOD, e - HOOD)
    # The side walls open up at the front.
    for s in (-1, 1):
        part -= Polygon([(s * (i - 1), -1), (s * (i + FLARE), -1), (s * (i + FLARE), 0),
                         (s * i, 3 * FLARE), (s * (i - 1), 3 * FLARE)]).extrude(SLOT).translate(0, 0, FLOOR)
    # The tongue: slits on three sides and a room below it.
    x0, x1 = HOLE_X - TONGUE_W / 2, HOLE_X + TONGUE_W / 2
    end = BOSS_Y + SLIT
    part -= block(x0 - SLIT, x1 + SLIT, ROOT, end, -1, FLOOR - TONGUE_T)
    part -= block(x0 - SLIT, x0, ROOT, end, -1, FLOOR + 1)
    part -= block(x1, x1 + SLIT, ROOT, end, -1, FLOOR + 1)
    part -= block(x0 - SLIT, x1 + SLIT, BOSS_Y, end, -1, FLOOR + 1)
    return part + clamp()


def kickstand(dy=0.0):
    """Return the flat part of the kickstand on the floor, moved to the rear by dy."""
    length = max(KS_FLAT, HOLE_EDGE + HOLE_L + 3)  # The hole can reach into the curve, which is drawn flat here.
    flat = Rectangle(KS_W, length + 10, fillet=max(KS_R, 0.2)).extrude(KS_T)
    flat = flat.translate(0, FREE_Y - (length + 10) / 2, FLOOR)
    flat -= block(-KS_W, KS_W, -90, FREE_Y - length, FLOOR - 1, FLOOR + 5)
    return (flat - hole_plug(FLOOR - 1, FLOOR + KS_T + 1, 0.0, HOLE_R)).translate(0, dy, 0)


def device():
    """Return the kickstand's flat part in its resting position."""
    return kickstand()


def clamp_test():
    """Return the middle of the holder alone, to test the hook. It does not depend on the kickstand's width."""
    m = TONGUE_W / 2 + 12
    return build() & block(HOLE_X - m, HOLE_X + m, -1, DEPTH + 1, -1, HGT + 1)


def printable(part):
    """Turn the part so that it stands on its front edge, at z = 0."""
    p = part.rotate(X, 90)
    return p.translate(0, 0, -p.bbox().min.z)


def parts():
    return {"holder": printable(build())}


def features():
    """Return the named features with their anchor, outward normal and settings."""
    w = OUT_W / 2
    return {
        "Floor": {"at": (w / 2, 20, FLOOR + 0.5), "normal": (0, 0, 1), "params": ["TONGUE_T", "KS_T"]},
        "Left lip": {"at": (-w + 3, 12, HGT + 0.5), "normal": (0, 0, 1), "params": ["LIP", "TOP_FIT"]},
        "Right lip": {"at": (w - 3, 12, HGT + 0.5), "normal": (0, 0, 1), "params": ["LIP", "TOP_FIT"]},
        "Left hood": {"at": (-w + 9, STOP_Y - 5, HGT + 0.5), "normal": (0, 0, 1), "params": ["HOOD"]},
        "Right hood": {"at": (w - 9, STOP_Y - 5, HGT + 0.5), "normal": (0, 0, 1), "params": ["HOOD"]},
        "Rear stop": {"at": (w / 2, DEPTH + 0.5, FLOOR / 2), "normal": (0, 1, 0), "params": ["KS_FLAT"]},
        "Tongue": {"at": (HOLE_X, ROOT + FREE_L / 2, FLOOR + 0.5), "normal": (0, 0, 1), "params": ["TONGUE_T"]},
        "Hook": {"at": (HOLE_X, BOSS_Y, TOP_Z + 0.5), "normal": (0, 0, 1),
                 "params": ["HOOK", "HOLE_W", "HOLE_L", "CLAMP_R", "HOLE_EDGE", "HOLE_LEFT", "HOLE_FIT"]},
    }


def labels():
    out = {"_views": {"front": "Open front, kickstand goes in", "back": "Rear stop", "top": "Top", "bottom": "Table side"}}
    out.update({k: {"at": list(v["at"]), "normal": list(v["normal"])} for k, v in features().items()})
    return out


def shared(a, b):
    """Return the volume two parts share, in mm3."""
    try:
        return float((a & b).volume)
    except Exception:  # The kernel raises when the parts do not touch.
        return 0.0


if __name__ == "__main__":
    if "--serve" in sys.argv:
        from printforge_configurator import serve
        port = int(sys.argv[sys.argv.index("--port") + 1]) if "--port" in sys.argv else 8769
        host = "0.0.0.0" if "--lan" in sys.argv else "127.0.0.1"
        serve(__file__, port=port, open_browser="--open" in sys.argv, host=host)
        sys.exit()

    part = build()
    size = part.bbox().size
    print(f"valid {part.is_valid()}, solids {len(part.solids())}, size {size[0]:.1f} x {size[1]:.1f} x {size[2]:.1f} mm, "
          f"volume {part.volume / 1000:.1f} cm3, tongue strain {strain():.2f} %, press {PRESS:.1f} mm")
    assert part.is_valid() and len(part.solids()) == 1, "the part must be one valid solid"
    # Kickstand poses: at rest and pushed fully in, clear; pulled out or lifted 1 mm, blocked.
    rest, over = shared(part, kickstand()), shared(part, kickstand(OVER - 0.05))
    pulled, lifted = shared(part, kickstand(-1.0)), shared(part, kickstand().translate(0, 0, 1.0))
    hook = shared(clamp(), kickstand().translate(0, 0, 1.0))
    print(f"overlap mm3: rest {rest:.2f}, pushed in {over:.2f}, pulled 1 mm {pulled:.1f}, "
          f"lifted 1 mm {lifted:.1f} (hook alone {hook:.1f})")
    assert rest < 0.01 and over < 0.01 and pulled > 1 and hook > 1, "the clamp does not hold as designed"

    stem = Path(__file__).with_suffix("")
    export_step(part, f"{stem}.step")
    export_stl(printable(part), f"{stem}.stl", tolerance=0.02)
    export_stl(printable(part), f"{stem}_holder.stl", tolerance=0.02)
    test = clamp_test()
    assert test.is_valid() and len(test.solids()) == 1, "the test piece must be one valid solid"
    ts = test.bbox().size
    print(f"test piece {ts[0]:.1f} x {ts[1]:.1f} x {ts[2]:.1f} mm, {test.volume / 1000:.1f} cm3")
    export_stl(printable(test), f"{stem}_clamp_test.stl", tolerance=0.02)
    Path(__file__).with_name("labels.json").write_text(json.dumps(labels(), indent=2))
    print(f"wrote {stem.name}.step, {stem.name}.stl, labels.json")
