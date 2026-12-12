"""Car trash bin for a cup holder, made with smlibpy.

A round bin that stands in the cup holder. Trash goes in through a TPU disc with swirl slits,
whose flaps bend in and spring back, so nothing falls out on a bend.
A ring screws onto the neck and clamps the disc on both faces.
The base screws onto the bottom stub and hides a coin pocket under the floor.
Parts: body, base and ring in PETG, the disc in TPU.
Z is up from the base underside, the bin stands on the cup holder floor.
Run `uv run car_trash_bin.py` for the STEP, the STLs and the labels, or add `--serve` for the configurator.
"""
import math

from smlibpy import (Align, Circle, Cone, Cylinder, Helix, Line, Plane, Polygon, Sphere, Stroke, Text, ThreePointArc, X,
                     Y, Z, sweep)

# 🚗 Cup holder size in mm. Measure your car.
HOLDER_D = 74.0      # Cup holder inside diameter at the top. [55:95].
HOLDER_BOT_D = 71.0  # Cup holder inside diameter at the bottom, smaller when it tapers. [50:95].
HOLDER_DEPTH = 60.0  # Cup holder depth. [30:100].

# 🎨 Look. The grip texture above the cup holder and your lettering.
TEXTURE = 1          # Grip texture. [choice: smooth, vertical ribs, horizontal rings, diamond studs].
TEXT = ""            # Lettering on the front, raised above the texture. [text:16].
TEXT_SIZE = 20.0     # Height of the capital letters. [8:40].

# 📏 Size.
BIN_H = 160.0        # Height of the whole bin, ring included. [100:220].

# 🖨️ Printer. Body, base and ring print standing, so radial walls use lines and floors use layers.
# The fits below follow the nozzle, so a different nozzle re-tunes the threads too.
NOZZLE = 0.4
LINE = 0.45          # Line width, about 1.1 x the nozzle.
LAYER = 0.2
HOLDER_FIT = 0.4     # Play per side in the cup holder.
THREAD_FIT = round(0.75 * NOZZLE, 2)  # Play per side in the threads, 0.3 for a 0.4 nozzle.

# 🔩 Threads: a 45 degree flank, so the teeth print standing without support.
PITCH = 4.0          # Thread pitch, one turn moves the base or the ring this far.
THREAD_D = 1.0       # Tooth depth.
THREAD_TIP = 0.4     # Flat on the tooth tip.

# 🗑️ Body: one tube with the floor on the bed, the base stub below and the neck on top.
WALL = 4 * LINE      # Tube wall, 4 lines.
FLOOR_T = 10 * LAYER  # Body floor, the ceiling of the coin pocket.
BASE_FLOOR = 10 * LAYER  # Base floor.
POCKET_H = 12.0      # Free height of the coin pocket, a stack of six 2 euro coins.
STUB_L = 12.0        # Length of the threaded stub under the body.
SHOULDER = 1.7       # Height of the 45 degree shoulder over the stub, which the base rim nests under.

# ✋ Texture details.
TEX_COUNT = 24       # Ribs or diamond studs around the tube.
TEX_PROUD = 1.0      # Height of the texture out of the tube wall.
TEX_PITCH = 4.0      # Ring spacing along the tube, for the horizontal rings.
GRIP_D = 3.0         # Vertical rib diameter.
TEXT_PROUD = 0.8     # Lettering height above the texture crests, or above a smooth tube.

# 🔘 Lid: a TPU disc clamped on a land between the neck rim and the ring lip.
SLITS = 6            # Swirl slits, which make as many flaps.
TPU_T = 5 * LAYER    # TPU disc thickness, 5 layers.
LAND = 4.5           # Width of the land that clamps the disc, which sets the opening.
SLIT_W = 0.6         # Slit width.
SLIT_SWIRL = 0.22    # Bow of each slit as a share of its length, zero for straight slits.
NECK_H = 14.0        # Height of the threaded neck under the disc.
LIP_T = 10 * LAYER   # Ring lip thickness over the disc.
RING_WALL = 4 * LINE  # Ring wall outside the grooves, 4 lines.
RING_GAP = 0.8       # Gap under the ring when it first touches the disc, the room to clamp it.
RING_NOTCHES = 30    # Finger notches around the ring.

# Derived sizes. The bin is round, so every size below is a radius.
R_OUT = HOLDER_D / 2 - HOLDER_FIT               # Tube outside at the cup holder top and above.
R_BOT = HOLDER_BOT_D / 2 - HOLDER_FIT           # Base outside, at the cup holder bottom.
GROOVE_R = R_BOT - RING_WALL                    # Base: outer radius of the grooves.
R_STUB = GROOVE_R - THREAD_FIT - THREAD_D       # Bottom stub: tooth root.
R_STUB_IN = R_STUB - WALL
R_NECK_GROOVE = R_OUT - RING_WALL
R_NECK = R_NECK_GROOVE - THREAD_FIT - THREAD_D  # Neck: tooth root.
R_NECK_IN = R_NECK - WALL
R_DISC = R_NECK                                 # Disc: as wide as the neck rim, inside the ring bore.
R_LAND = R_NECK - LAND                          # The neck rim and the ring lip both reach in to the opening.
OPENING_D = 2 * R_LAND                          # The flap zone, 58 mm in a 74 mm cup holder.

Z_STUB = BASE_FLOOR + POCKET_H                  # Stub end, where the body floor lies on the bed.
Z_JOINT = Z_STUB + STUB_L                       # Top of the stub, where the 45 degree shoulder starts.
Z_LEDGE = Z_JOINT + SHOULDER                    # Base rim top, against the body ledge.
Z_LIP = BIN_H - LIP_T                           # Ring lip underside.
Z_NECK_TOP = Z_LIP - TPU_T                      # Neck rim, under the disc.
Z_NECK = Z_NECK_TOP - NECK_H                    # Neck shoulder.
Z_RING = Z_NECK + RING_GAP                      # Ring bottom.
Z_RIBS = (HOLDER_DEPTH + 3.0, Z_NECK - 3.0)     # Grip texture from above the cup holder to under the neck.
TOOTH = TEX_PROUD + 0.5                         # Half base of the 45 degree rings, with a 0.4 mm crest.


def tooth_hw(x):
    """Return the tooth half width at x outward from the root; the flanks are 45 degrees when TD = (TB - tip) / 2."""
    return THREAD_TIP / 2 + (THREAD_D - x)


def check_design():
    """Check the design rules. The configurator shows a failed rule in its build log."""
    assert min(WALL, RING_WALL) >= 2 * LINE, "a wall is thinner than two lines"
    assert R_BOT <= R_OUT, "the cup holder bottom is wider than its top"
    assert HOLDER_DEPTH > Z_LEDGE + 5, "the cup holder is too shallow for the base"
    assert Z_RIBS[1] - Z_RIBS[0] > 10 or TEXTURE == 0, "no room for the grip texture: make the bin taller"
    assert TEXTURE in (0, 1, 2, 3), "TEXTURE is 0, 1, 2 or 3"
    assert TEX_PITCH >= 2 * TOOTH, "the rings are closer than their base is wide"
    assert R_LAND < R_NECK_IN - 1, "the opening is wider than the neck: the disc has no land to sit on"
    assert R_STUB_IN > 20, "the stub is too narrow"
    assert tooth_hw(0) * 2 < PITCH - 0.8, "the teeth are too wide for the pitch"
    assert SLIT_W >= LINE, "the slits are narrower than one line and close up"
    if TEXT.strip():
        assert TEXT_SIZE <= Z_RIBS[1] - Z_RIBS[0] - 4, "the lettering is taller than the grip zone: make it smaller"


def revolve_profile(pts):
    """Revolve a closed (r, z) outline about Z into a solid."""
    return Polygon(*pts).on(Plane.front).revolve(Z)


def cyl(r, h, z=0.0):
    return Cylinder(r, h, align=(Align.CENTER, Align.CENTER, Align.MIN)).translate(0, 0, z)


def thread(r_root, z0, h, groove=False):
    """Sweep a 45 degree tooth up a right-hand helix whose tooth bottom starts at z0.

    The tooth stands on the root radius r_root and sinks 0.05 mm into it.
    A groove is the same tooth grown by the fit and reaching 0.5 mm inside the root, to cut a nut.
    Every thread here uses the same helix phase, so a groove always holds its tooth in the assembly.
    """
    c = THREAD_FIT * math.sqrt(2) if groove else 0.0
    x0, x1 = (-0.5, THREAD_D + THREAD_FIT) if groove else (-0.05, THREAD_D)
    hw0, hw1 = tooth_hw(x0) + c, tooth_hw(x1) + c
    prof = Polygon((x0, -hw0), (x0, hw0), (x1, hw1), (x1, -hw1))
    zc = z0 + tooth_hw(0)  # The helix carries the tooth centre.
    # The shared helix passes angle 0 at z = 0, so at height zc it is at this angle.
    angle = 360.0 * (zc / PITCH - math.floor(zc / PITCH))
    t = sweep(prof, Helix(PITCH, h, r_root + (x0 + x1) / 2, center=(0, 0, zc)))
    return t.rotate(Z, angle) if angle > 1e-9 else t


def body():
    """The tube: floor on the bed, the threaded stub, shoulder, tapered zone, grip zone and neck."""
    outer = revolve_profile([
        (0, Z_STUB), (R_STUB, Z_STUB), (R_STUB, Z_JOINT), (R_STUB + SHOULDER, Z_LEDGE), (R_BOT, Z_LEDGE),
        (R_OUT, HOLDER_DEPTH), (R_OUT, Z_NECK), (R_NECK, Z_NECK), (R_NECK, Z_NECK_TOP), (0, Z_NECK_TOP)])
    # The cavity: 45 degree cones where it widens over the stub and narrows into the neck and its land.
    z_in0 = Z_STUB + FLOOR_T
    z_a = Z_JOINT + 1.0                   # Inner cone start, so the wall across the shoulder stays about 2 mm.
    r_mid = R_OUT - WALL
    r_bot_in = R_BOT - WALL + (R_OUT - R_BOT) * (z_a + (r_mid - R_STUB_IN) - Z_LEDGE) / (HOLDER_DEPTH - Z_LEDGE)
    r_b = min(r_bot_in, r_mid)
    z_b = z_a + (r_b - R_STUB_IN)
    z_c = Z_NECK - (r_mid - R_NECK_IN) - 1.0  # Inner cone into the neck, a wall inside it, ending in the disc land.
    z_d = z_c + (r_mid - R_LAND)
    assert z_d < Z_NECK_TOP - 1.0, "the neck is too short for the cone to the disc land"
    cavity = revolve_profile([
        (0, z_in0), (R_STUB_IN, z_in0), (R_STUB_IN, z_a), (r_b, z_b), (r_mid, max(HOLDER_DEPTH, z_b + 0.1)),
        (r_mid, z_c), (R_LAND, z_d), (R_LAND, Z_NECK_TOP + 1), (0, Z_NECK_TOP + 1)])
    b = outer - cavity
    # Threads: the stub tooth stops 1.5 mm short of each end, the neck tooth 1.2 mm.
    b += thread(R_STUB, Z_STUB + 1.5, STUB_L - 3.0 - 2 * tooth_hw(0))
    b += thread(R_NECK, Z_NECK + 1.2, Z_NECK_TOP - Z_NECK - 2.4 - 2 * tooth_hw(0) - 1.0)
    # The letters go on first; ribs and studs keep out of their label zone, rings run under them.
    word = lettering()
    if word is not None:
        b = b.fuse(word)
    b = texture(b)
    return b


def ring_ridge(z):
    """A 45 degree ridge all round the tube at height z, for the horizontal rings."""
    r0 = R_OUT - 0.3
    return revolve_profile([(r0, z - TOOTH), (R_OUT + TEX_PROUD, z - TOOTH + TEX_PROUD + 0.3),
                            (R_OUT + TEX_PROUD, z + TOOTH - TEX_PROUD - 0.3), (r0, z + TOOTH)])


def label_zone():
    """Return the lettering's place as (half angle in degrees round -Y, z low, z high), or None."""
    if not TEXT.strip():
        return None
    bb = Text(TEXT.strip(), TEXT_SIZE).bbox()
    zc = (Z_RIBS[0] + Z_RIBS[1]) / 2
    return math.degrees((bb.size.x / 2 + 3.0) / R_OUT), zc - bb.size.y / 2 - 3.0, zc + bb.size.y / 2 + 3.0


def in_label(angle, zc, half_w, half_h):
    """True when a feature centred at angle (degrees from +X) and height zc, half_w around and half_h high,
    reaches into the label zone. Ribs and studs stay out of it, so the letters stand on the smooth tube."""
    zone = label_zone()
    if zone is None:
        return False
    da = abs((angle + 90.0 + 180.0) % 360.0 - 180.0)
    return da < zone[0] + math.degrees(half_w / R_OUT) and zc + half_h > zone[1] and zc - half_h < zone[2]


def texture(b):
    """Add the grip texture that TEXTURE names to the tube between Z_RIBS. Every texture prints without support."""
    z0, z1 = Z_RIBS
    h = z1 - z0
    if TEXTURE == 1:
        # Vertical ribs, half sunk in the wall. Each starts on a 45 degree cone and ends in a half ball.
        # A rib that crosses the label zone stops under it and starts again over it.
        r_c = R_OUT + TEX_PROUD - GRIP_D / 2

        def rib(za, zb):
            return (Cone(0.01, GRIP_D / 2, GRIP_D / 2, align=(Align.CENTER, Align.CENTER, Align.MIN))
                    + cyl(GRIP_D / 2, zb - za - GRIP_D / 2, GRIP_D / 2)
                    + Sphere(GRIP_D / 2).translate(0, 0, zb - za)).translate(r_c, 0, za)

        full, zone, ribs = rib(z0, z1), label_zone(), []
        for i in range(TEX_COUNT):
            a = 360.0 * i / TEX_COUNT
            if not in_label(a, (z0 + z1) / 2, GRIP_D / 2, h / 2):
                ribs.append(full.rotate(Z, a))
                continue
            for za, zb in ((z0, zone[1] - GRIP_D / 2), (zone[2] + GRIP_D / 2, z1)):
                if zb - za > 2 * GRIP_D:
                    ribs.append(rib(za, zb).rotate(Z, a))
        return b.fuse(*ribs)
    if TEXTURE == 2:
        # Horizontal rings with 45 degree flanks and a flat crest.
        n = int((h - 2 * TOOTH) // TEX_PITCH) + 1
        zs = [z0 + TOOTH + (h - 2 * TOOTH - (n - 1) * TEX_PITCH) / 2 + i * TEX_PITCH for i in range(n)]
        return b.fuse(*[ring_ridge(z) for z in zs])
    if TEXTURE == 3:
        # Diamond studs on staggered rows: flat-topped, with 38 degree sides and gaps between them.
        step = 360.0 / TEX_COUNT
        w = 2 * math.pi * R_OUT / TEX_COUNT * 0.78       # Diagonal around the tube.
        hd = w * 1.25                                    # Diagonal along the tube.
        dz = hd / 2 + 0.6                                # Row pitch.
        rhomb = Polygon((-w / 2, 0), (0, -hd / 2), (w / 2, 0), (0, hd / 2))
        stud = rhomb.extrude(TEX_PROUD + 0.3, taper=38).translate(0, 0, -0.3).rotate(X, 90).translate(0, -R_OUT, 0)
        studs = []
        for r in range(int((h - hd) // dz) + 1):
            zc = z0 + hd / 2 + r * dz
            for i in range(TEX_COUNT):
                a = (i + 0.5 * (r % 2)) * step
                if not in_label(-90.0 + a, zc, w / 2, hd / 2):
                    studs.append(stud.translate(0, 0, zc).rotate(Z, a))
        return b.fuse(*studs)
    return b


def lettering():
    """The TEXT wrapped round the front of the tube (-Y), raised TEXT_PROUD over the texture, or None."""
    if not TEXT.strip():
        return None
    sk = Text(TEXT.strip(), TEXT_SIZE)
    bb = sk.bbox()
    h = (TEX_PROUD if TEXTURE else 0.0) + TEXT_PROUD
    # A flat slab of letters from 0.5 mm inside the tube to h out, bent round the tube axis.
    x0, length = bb.min.x - 1.0, bb.size.x + 2.0
    ang = math.degrees(length / R_OUT)
    assert ang < 300, "the lettering is longer than the tube is round: use fewer or smaller letters"
    slab = sk.extrude(h + 0.5).translate(0, 0, -0.5)
    bent = slab.bend(-ang, start=0, end=length, plane=Plane((x0, 0, 0), x_dir=(1, 0, 0), z_dir=(0, -1, 0)))
    # The bend axis lies R_OUT under the slab: move it to the origin, centre the word on top,
    # then stand it up so the letters face -Y and read left to right.
    word = bent.translate(-x0, 0, R_OUT).rotate(Y, -ang / 2).rotate(X, 90)
    return word.translate(0, 0, (Z_RIBS[0] + Z_RIBS[1]) / 2 - (bb.min.y + bb.max.y) / 2)


def base():
    """The coin pocket: a cup with a grooved bore and a 45 degree bevel inside its rim."""
    bevel_r0 = R_STUB + 0.5                     # Bevel 0.5 mm outside the body shoulder.
    cup = revolve_profile([
        (0, 0), (R_BOT, 0), (R_BOT, Z_LEDGE), (bevel_r0 + SHOULDER, Z_LEDGE),
        (R_STUB + THREAD_FIT, Z_JOINT - (bevel_r0 - R_STUB - THREAD_FIT)), (R_STUB + THREAD_FIT, BASE_FLOOR),
        (0, BASE_FLOOR)])
    # The groove runs from above the floor out through the rim.
    z0 = BASE_FLOOR + 0.8
    return cup - thread(R_STUB, z0, Z_LEDGE - z0 + 2, groove=True)


def ring():
    """The screw ring: a grooved band with a lip over the disc and finger notches.

    A 45 degree lead-in at the bottom of the bore removes the feather where the thread ridge runs out.
    """
    r = revolve_profile([
        (R_NECK + THREAD_FIT, Z_RING + THREAD_D + 0.3), (R_NECK_GROOVE + 0.3, Z_RING), (R_OUT, Z_RING), (R_OUT, BIN_H - 1.0), (R_OUT - 1.0, BIN_H),
        (R_LAND + 1.0, BIN_H), (R_LAND, BIN_H - 1.0), (R_LAND, Z_LIP), (R_NECK + THREAD_FIT, Z_LIP)])
    # The groove keeps 0.3 mm under the lip, and enters through the ring bottom.
    top = Z_LIP - 0.3 - 2 * (tooth_hw(-0.5) + THREAD_FIT * math.sqrt(2))
    z0 = Z_RING - 6.0
    r -= thread(R_NECK, z0, top - z0, groove=True)
    if RING_NOTCHES:
        notch = cyl(1.0, BIN_H, 0).translate(R_OUT + 0.4, 0, 0)
        for i in range(RING_NOTCHES):
            r -= notch.rotate(Z, 360.0 * (i + 0.5) / RING_NOTCHES)
    return r


def slit(a):
    """One swirl slit from the centre out to the edge of the opening, bowed by SLIT_SWIRL."""
    rs = R_LAND - 2.0
    ca, sa = math.cos(math.radians(a)), math.sin(math.radians(a))
    end = (rs * ca, rs * sa, 0)
    mid = (0.5 * end[0] - SLIT_SWIRL * rs * sa, 0.5 * end[1] + SLIT_SWIRL * rs * ca, 0)
    path = ThreePointArc((0, 0, 0), mid, end) if SLIT_SWIRL > 0 else Line((0, 0, 0), end)
    return Stroke(path, SLIT_W)


def disc():
    """The TPU flap disc, on the neck rim."""
    sk = Circle(R_DISC)
    for i in range(SLITS):
        sk = sk - slit(360.0 * i / SLITS)
    return sk.extrude(TPU_T).translate(0, 0, Z_NECK_TOP)


def parts():
    """Return every part by name in the use frame."""
    return {"body": body(), "base": base(), "ring": ring(), "disc": disc()}


def print_parts():
    """Return every part by name in its print orientation, for the configurator's Parts tab."""
    return {name: for_print(p, PRINT_FLIP[name]) for name, p in parts().items()}


def build():
    """Return the assembly as a list of separate parts."""
    check_design()
    return list(parts().values())


def device():
    """Return the cup holder as a tapered cup with a 2 mm wall, for the ghost view."""
    r0, r1 = HOLDER_BOT_D / 2, HOLDER_D / 2
    return revolve_profile([(0, -2), (r0 + 2, -2), (r1 + 2, HOLDER_DEPTH), (r1, HOLDER_DEPTH), (r0, 0), (0, 0)])


def keep_clear():
    """Return the volumes that must stay empty: the coin pocket and the throat under the flaps."""
    return [cyl(R_STUB - 0.5, POCKET_H - 1.0, BASE_FLOOR + 0.5),
            cyl(R_LAND - 0.5, Z_NECK_TOP - Z_NECK - 2, Z_NECK + 1)]


def features():
    """Return the named features with an anchor, an outward normal and the settings behind each."""
    z_mid = (Z_RIBS[0] + Z_RIBS[1]) / 2
    return {
        "Flap disc (TPU)": {"at": (R_LAND / 2, 0, Z_NECK_TOP + TPU_T + 0.5), "normal": (0, 0, 1),
                            "params": ["HOLDER_D"]},
        "Screw ring": {"at": (0, -R_OUT - 0.5, (Z_RING + BIN_H) / 2), "normal": (0, -1, 0),
                       "params": ["BIN_H"]},
        "Grip texture": {"at": (0, -(R_OUT + TEX_PROUD) - 0.5, z_mid), "normal": (0, -1, 0),
                         "params": ["TEXTURE", "TEXT", "TEXT_SIZE"]},
        "Holder zone": {"at": (0, -(R_OUT + R_BOT) / 2 - 0.5, (Z_LEDGE + HOLDER_DEPTH) / 2), "normal": (0, -1, 0),
                        "params": ["HOLDER_D", "HOLDER_BOT_D", "HOLDER_DEPTH", "HOLDER_FIT"]},
        "Base (coin pocket)": {"at": (0, -R_BOT - 0.5, Z_LEDGE / 2), "normal": (0, -1, 0),
                               "params": ["HOLDER_BOT_D"]},
        "Cup holder": {"at": (0, HOLDER_D / 2 + 2.5, HOLDER_DEPTH / 2), "normal": (0, 1, 0),
                       "params": ["HOLDER_D", "HOLDER_BOT_D", "HOLDER_DEPTH"]},
    }


def labels():
    """Return the named anchors in the frame of the STEP, for render_views.py."""
    out = {"_views": {"top": "Flap lid", "bottom": "Base"}}
    for name, f in features().items():
        if name != "Cup holder":
            out[name] = {"at": list(f["at"]), "normal": list(f["normal"])}
    return out


# Print orientation per part: the ring prints with its lip on the bed.
PRINT_FLIP = {"body": False, "base": False, "ring": True, "disc": False}
BED = 256.0


def for_print(p, flip):
    if flip:
        p = p.rotate(X, 180)
    low = p.bbox().min
    return p.translate(-low.x, -low.y, -low.z)


def shared(a, b):
    """Return the volume two parts share, and 0 when they do not touch."""
    try:
        return float((a & b).volume or 0.0)
    except Exception:
        return 0.0


def merge_stls(items, out):
    """Join binary STLs into one, each moved by (dx, dy). The parts stay separate shells."""
    import struct
    tris = []
    for path, (dx, dy) in items:
        data = open(path, "rb").read()
        n = struct.unpack("<I", data[80:84])[0]
        for i in range(n):
            o = 84 + i * 50
            v = list(struct.unpack("<12f", data[o:o + 48]))
            for k in (3, 6, 9):
                v[k] += dx
                v[k + 1] += dy
            tris.append(struct.pack("<12fH", *v, 0))
    with open(out, "wb") as f:
        f.write(b"car trash bin plate".ljust(80, b" "))
        f.write(struct.pack("<I", len(tris)))
        f.writelines(tris)


if __name__ == "__main__":
    import json
    import sys
    if "--serve" in sys.argv:
        from printforge_configurator import serve
        port = int(sys.argv[sys.argv.index("--port") + 1]) if "--port" in sys.argv else 8769
        host = "0.0.0.0" if "--lan" in sys.argv else "127.0.0.1"  # Use --lan to open the page from a phone.
        serve(__file__, port=port, open_browser="--open" in sys.argv, host=host)
        sys.exit()

    from smlibpy import export_step, export_stl

    check_design()
    ps = parts()
    for name, p in ps.items():
        assert p.is_valid(), f"{name}: invalid solid"
        assert len(p.solids()) == 1, f"{name}: {len(p.solids())} solids"
    export_step(list(ps.values()), "car_trash_bin.step")
    with open("labels.json", "w") as f:
        json.dump(labels(), f, indent=1)

    # No two parts overlap as assembled, and each threaded part runs into its mate half a pitch off.
    names = list(ps)
    for i, a in enumerate(names):
        for b in names[i + 1:]:
            v = shared(ps[a], ps[b])
            assert v < 0.5, f"{a} and {b} overlap by {v:.2f} mm3"
    for name in ("base", "ring"):
        v = shared(ps["body"], ps[name].translate(0, 0, PITCH / 2))
        assert v > 1.0, f"{name}: its grooves do not hold the body's teeth"

    for name, p in ps.items():
        pr = for_print(p, PRINT_FLIP[name])
        s = pr.bbox().size
        assert s.x <= BED and s.y <= BED and s.z <= BED, f"{name}: does not fit the bed"
        export_stl(pr, f"car_trash_bin_{name}.stl", tolerance=0.05, angle=8.0)
        print(f"{name:5s} print {s.x:6.1f} x {s.y:6.1f} x {s.z:6.1f} mm, {p.volume / 1000:5.1f} cm3")
    # The PETG parts share one plate, in a row; the TPU disc prints on its own plate.
    x, row = 2.0, []
    for name in ("body", "base", "ring"):
        row.append((f"car_trash_bin_{name}.stl", (x, 2.0)))
        x += for_print(ps[name], PRINT_FLIP[name]).bbox().size.x + 6.0
    assert x - 6.0 <= BED, "the PETG parts do not fit one plate"
    merge_stls(row, "car_trash_bin_petg_plate.stl")
    print(f"bin {2 * (R_OUT + TEX_PROUD):.1f} mm over the texture, {2 * R_OUT:.1f} at the holder top, "
          f"{2 * R_BOT:.1f} at the base, {BIN_H:.0f} tall")
    print(f"opening {OPENING_D:.0f} mm, coin pocket {2 * (R_STUB + THREAD_FIT):.1f} x {POCKET_H:.0f} mm, "
          f"trash volume about {math.pi * (R_OUT - WALL) ** 2 * (Z_NECK - Z_STUB - FLOOR_T) / 1e6:.2f} l")
    print("wrote car_trash_bin.step, car_trash_bin_{body,base,ring,disc}.stl, car_trash_bin_petg_plate.stl, labels.json")
