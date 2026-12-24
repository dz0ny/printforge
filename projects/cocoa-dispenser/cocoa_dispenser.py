"""Cocoa duster for latte art, made with smlibpy.

The knob moves the cocoa cup: pull it up and push it down again. There is no spring.
Both ways the rack clicks past a striker tongue in the lid: one tap per tooth, which shakes the cup.
With PULL_KNOB off, a button and a spring take the place of the knob: each press moves the cup down and the spring lifts it.
The cocoa falls through the fine sieve onto a stencil that locks into the body bottom with a bayonet.
Three ribs in a triangle hold the cup on the rod, so nothing covers the middle of the sieve.
Parts: body, stencil, cocoa cup with the sieve and the rack rod, lid with tongue, and the knob.
Z is up from the body underside and the rack faces +X.
Run `uv run cocoa_dispenser.py` for the STEPs, STLs and labels, or add `--serve` for the configurator.
"""
import inspect
import math

from smlibpy import (Align, ArcSlot, Box, Circle, Cylinder, Ellipse, Helix, Line, Plane, Polygon, Polyline, Rectangle,
                     Slot, Sphere, Stroke, ThreePointArc, Wire, X, Y, Z, make_face, sweep)

# ☕ Coffee cup, only for the ghost view: the dispenser is held just above it.
CUP_D = 90.0         # Cup rim outside diameter.
CUP_H = 70.0         # Cup height below the rim.

# 🖨️ Printer. Every part prints flat, so X and Y use lines and Z uses layers.
NOZZLE = 0.4
LINE = 0.45          # Line width, about 1.1 x the nozzle.
LAYER = 0.16

# 🫙 Body: one tube with the stencil at the bottom, then the drop chamber and the cocoa cup.
HOP_H = 80.0         # Tube height above the cup's lowest point. [40:130].
WALL = 3 * LINE      # Tube wall between the two bands, 3 lines. The bands keep their own thickness. [1.2:4].

# ✋ Grip.
GRIP_RIBS = 12       # Number of vertical grip ribs: round rods half sunk into the tube wall. [0:24].
GRIP_D = 3.0         # Rib diameter.
GRIP_PROUD = 1.8     # Rib height out of the tube wall.

# 🕳️ Sieve: the floor of the cocoa cup, with fine holes that are vertical in the print.
SIEVE_D = 60.0       # Cocoa cup outside diameter, which slides in the body bore. [30:62].
SIEVE_T = 6 * LAYER  # Sieve floor thickness. [0.8:2].
SIEVE_HOLE = 0.8     # Hole diameter, 0.8 for cocoa and 0.6 to 0.7 for cinnamon. [0.6:1.2].
SIEVE_PITCH = 1.7    # Hole spacing on a hex grid, so the web is two lines at 0.45.

# 🧺 Cocoa cup wall and its play in the body bore.
SKIRT_H = 30.0       # Cup wall above the sieve floor, for a fill of 20 to 25 mm. [10:32].
SKIRT_W = 4 * LINE   # Cup wall, 4 lines. [1.2:3].
SIEVE_PLAY = 0.3     # Clearance per side of the cup in the body bore. [0.15:0.6].

# 🔺 Carrier: three ribs from the cup wall up and in, which meet under the rod.
RIB_W = 3.0          # Rib width across.
RIB_D = 3.0          # Rib depth along the radius.
RIB_LEAN = 45.0      # Rib lean from vertical: a steeper rib is longer, and over 45 it needs supports. [25:45].

# 🦷 Rod and rack: the tapper.
ROD_SQ = 6.0         # Rod square side.
RACK_PITCH = 3.0     # Tooth pitch along the rod, one tap per tooth, longer for a gentler flank. [1:4].
RACK_DEPTH = 1.3     # Tooth depth into the rod face.

# 🖼️ Stencil: a disc with a grip flange and a collar that goes up into the body bore from below.
STENCIL_T = 6 * LAYER  # Stencil disc thickness, which is also the grip flange. [0.8:2].
STENCIL_PLAY = 0.3   # Clearance per side of the collar in the bore. [0.15:0.6].
COLLAR_W = 1.0       # Collar wall: 2 lines with 0.1 to spare for the mesh facets, thin so its snap tabs flex. [0.9:3].
STENCIL = 0          # Stencil shape. [choice: heart, the year 2027, bear, smiling face, euro sign].
SHAPE_W = 50.0       # Heart width, 28 mm from the centre to its lobes, 0.7 mm inside the collar; the other shapes reach as far. [36:50].
BRIDGE = 1.6         # Width of the bridges that hold the islands of a shape, such as the bear's eyes.
EAR_L = 6.0          # Reach of the two grip ears past the flange, to pull the stencil off. [4:12].
EAR_W = 20.0         # Ear width, a finger wide. [14:36].
EAR_H = 0.0          # Height of a raised lip on each ear, outside the body. 0 leaves the ears flat. [0:8].

# 🫰 Snap fit of the stencil: push it straight up into the body bottom until it clicks, pull the ears to take it off.
SNAP_BEAD = 0.64     # Bead on each snap tab, out from the collar. Less the play, it is the bite in the body groove. [0.4:0.9].
SNAP_Z = 50 * LAYER  # Bead and groove centre above the flange, 8 mm: a long tab bends little at its root.
SNAP_FLAT = 0.32     # Flat crest of the bead; its flanks are 45 degrees.
SNAP_TAB_W = 12.0    # Width of each of the two snap tabs, above the ears.
GUIDE_H = 20 * LAYER  # Height of the collar between the tabs, 3.2 mm: it only guides the stencil into the bore. [1.6:8].
SNAP_ROOT = 0.8      # 45 degree fillet inside the collar foot, so a tab does not bend from a sharp corner.
SNAP_SLOT = 1.2      # Width of the slots that free a tab from the collar.
BOT_WALL = 2.25      # Body wall at the bottom band, from the bore out: 5 lines, with the snap groove in it.
KEY_W = 4.0          # Width of the key on the collar that sets the way the shape points.
KEY_D = 1.1          # Key reach out of the collar.
KEY_H = 20 * LAYER   # Key height above the flange, 3.2 mm.

# 🔒 Bayonet of the lid: three lugs on its plug, in L grooves in the body top.
LUG_H = 2.4          # Lug height.
LUG_D = 1.0          # Lug reach into the body wall.
LUG_A = 20.0         # Lug width in degrees.
LOCK_Z = 3.0         # Lug underside above the flange, which leaves body wall under the groove.
TWIST = 35.0         # Twist from the entry slot to the locked place, in degrees.
BAY_WALL = 4.0       # Body wall at the bayonet ring, from the bore out.
DETENT = 0.3         # Bump on the groove floor that the lug clicks over, so taps do not twist it loose.

# 🌫️ Drop chamber, so the hole pattern mixes into an even cloud of cocoa.
DROP_H = 20.0        # Height between the stencil lip and the sieve at full press. [8:40].

# 🔘 Lid and button travel.
STROKE = 21.0        # Knob or button travel. With the knob, a whole number of teeth, so the tongue rests in a valley at both stops. [6:24].
ROD_PLAY = 0.3       # Clearance per side of the rod in the square guide of the lid. [0.15:0.6].
LID_T = 16 * LAYER   # Lid plate thickness. [1.6:5].
LID_PLUG = 6.0       # Depth of the lid plug in the tube.
LID_FIT = 0.2        # Clearance per side of the lid plug in the tube. [0.05:0.5].
POUR_ANGLE = 140.0   # Pour opening in the lid: an arc between the button and the plug, on the -X side. [0:220].

# 🧲 Lid hub and spring seat.
LID_R = 1.0          # Round on the top edge of the guide hub.
HUB_D = 15.0         # Guide hub diameter, with two lines of wall outside the tongue pocket.
HUB_DOWN = 9.0       # Hub reach below the plug, for a longer guide and room for the tongue.
SEAT_DEPTH = 8 * LAYER  # Spring seat depth in the lid top. [0.8:3].
SPRING_PLAY = 1.0    # Clearance per side around the spring in the seat and the button skirt. [0.3:2].

# 🔲 Button.
BTN_WALL = 4 * LINE  # Button skirt wall, 4 lines. [1.2:6].
BTN_TOP = 6.5        # Solid cap above the skirt, which holds the rod socket under the finger dimple.
SOCKET = 4.0         # Rod depth in the button socket.
ROD_PRESS = 0.05     # Tight socket clearance per side, for a drop of glue.

# 👅 Striker tongue: a finger in the lid hub that the rack clicks past.
TONGUE_T = 2 * LINE  # Tongue thickness of 2 lines, thin enough to flex 1 mm.
TONGUE_L = 12.0      # Tongue length from its root to the tip, long so the root bends little. [6:16].
TONGUE_W = 4.5       # Tongue width.
TONGUE_BITE = 0.7    # Reach of the tip into the teeth, which is the bend per tooth. [0.3:1.2].
TONGUE_FLEX = 1.6    # Free room behind the tongue, so its end can swing out with the rod pushed to it.

# 🧮 Tongue root and force estimates.
TONGUE_ROOT = 2.0    # Solid lid above the tongue root.
ROOT_R = 1.0         # Gusset at the tongue root on the flex side.
TOOTH_MU = 0.3       # Friction of the tongue tip on a tooth flank, PETG on PETG.
PETG_E = 2000.0      # Printed PETG modulus in MPa, for the tongue and spring force estimates.
PETG_G = PETG_E / 2.7  # Shear modulus, for the twist in the spring coils.
SIEVE_LOAD = 1.0     # Weight in N that the spring lifts: the basket and the cocoa on it.

# 🤏 Knob: no spring. The hand pulls the knob up and pushes it down, and the rack taps both ways.
PULL_KNOB = True     # A push-pull knob with no spring, or a button on a spring. [0:1].
KNOB_D = 40.0        # Knob head diameter: the lip that two fingers pull on. [34:46].
KNOB_HEAD = 20 * LAYER  # Head thickness: a flat disc, 3.2 mm. [2.4:8].
NECK_D = 13.0        # Neck diameter under the head: the rod socket with four lines of wall. [13:26].
NECK_H = 15.0        # Neck height: the finger room under the head with the knob down. [12:20].
KNOB_SOCKET = 8.0    # Rod depth in the neck.
KNOB_FIT = 0.1       # Clearance per side of the rod in the neck socket.
PIN_D = 2.0          # Cross hole through the neck and the rod, for a piece of 1.75 mm filament as the pin.

# 🌀 Spring, when PULL_KNOB is off: a printed tube spring or a bought metal spring.
PRINT_SPRING = True  # Print the tube spring, or use a bought metal spring. [0:1].
PRELOAD = 2.5        # Spring compression at rest, against rattle and for the return over the last tooth. [2:4].
TS_TURNS = 3         # Turns of each slot, softer and longer when more.
TS_COIL = 2.0        # Coil height between two slots, stiffer when taller. [1.8:3].
TS_SLOT = 1.7        # Slot height, which each coil gives as travel. [1.5:2.5].

# 🧵 Printed tube spring: a thick tube with helical slots through its wall, which prints standing.
TS_OD = 26.0         # Outside diameter.
TS_ID = 17.0         # Inside diameter, over the lid hub.
TS_STARTS = 3        # Slots side by side, like a three-start thread, so each slot ceiling overhangs less per layer.
TS_END = 2.0         # Solid ring at each end.

# 🔩 Bought metal spring, when PRINT_SPRING is off.
METAL_OD = 19.0      # Outside diameter, for wire of 0.8 to 1 mm, so it goes over the lid hub. [18:22].
METAL_L = 32.0       # Free length. [24:40].
METAL_SOLID = 10.0   # Fully compressed length. [4:16].

# Derived values.
TS_PITCH = TS_STARTS * (TS_COIL + TS_SLOT)  # Rise of one slot per turn.
TS_GAPS = TS_STARTS * TS_TURNS             # Slots that a vertical line through the wall crosses, the same at every angle.
if PRINT_SPRING:
    SPRING_OD = TS_OD
    SPRING_L = 2 * TS_END + TS_TURNS * TS_PITCH + TS_SLOT
    SPRING_SOLID = SPRING_L - TS_GAPS * TS_SLOT
else:
    SPRING_OD, SPRING_L, SPRING_SOLID = METAL_OD, METAL_L, METAL_SOLID
SPRING_ID = TS_ID if PRINT_SPRING else METAL_OD - 2  # Wire of up to 1 mm.
ROD_D = ROD_SQ * math.sqrt(2)              # The rod diagonal, which round bores must clear.
SEAT_D = SPRING_OD + 2 * SPRING_PLAY
BTN_CAV_D = SPRING_OD + 2 * SPRING_PLAY
BTN_D = BTN_CAV_D + 2 * BTN_WALL
BTN_CAV = SPRING_L - PRELOAD - STROKE - SEAT_DEPTH   # Skirt depth, so the spring at rest fits exactly.
HOP_ID = SIEVE_D + 2 * SIEVE_PLAY      # Tube bore, which guides the cup.
HOP_D = HOP_ID + 2 * WALL
FLANGE_D = HOP_ID + 8 * LINE  # Stencil flange, 4 lines past the bore. It does not follow WALL, so every stencil fits every body.
COLLAR_OD = HOP_ID - 2 * STENCIL_PLAY
COLLAR_ID = COLLAR_OD - 2 * COLLAR_W    # The window under the cocoa, over the coffee cup.
CAP_DROP = 0.5                          # Gap between the lid plate and the tube rim: the locked lugs hang on the groove floor.
GROOVE_FLOOR = LOCK_Z - CAP_DROP        # Groove floor above the body underside.
GROOVE_H = LUG_H + CAP_DROP + DETENT + 0.2  # Groove height, so the lug can lift over the bump.
COLLAR_H = SNAP_Z + SNAP_FLAT / 2 + SNAP_BEAD + 3 * LAYER  # Collar height above the flange: three layers past the bead.
BAY_H = GROOVE_FLOOR + GROOVE_H + 2.0   # Height of the thick bayonet ring in the body.
STENCIL_TOP = COLLAR_H                  # Collar top in the use frame: the flange sits on the body rim.
BOT_H = SNAP_Z + SNAP_FLAT / 2 + SNAP_BEAD + 2.0  # Height of the bottom band, 2 mm past the snap groove.
EAR_IN = FLANGE_D / 2 + GRIP_PROUD + 1.0   # Inner face of the ear tabs, 1 mm outside the grip ribs.
BODY_Z = STENCIL_TOP + DROP_H           # Body frame origin: the sieve underside at full press.
BAY_ANGLES = [90.0 + 120.0 * k for k in range(3)]  # Entry slot centres.
HUB_BOT = HOP_H - LID_PLUG              # Lid hub underside, body frame.
LID_TOP = HOP_H + LID_T
HUB_TOP = LID_TOP                       # The hub is flush with the lid top, inside the spring.
HUB_LOW = HUB_BOT - HUB_DOWN            # Hub underside, body frame.
TRAVEL = STROKE                         # Cup travel: the button lands on the lid at full press.
SIEVE_REST = TRAVEL                     # Cup underside at rest, body frame.
CARRIER_D = ROD_D + 2 * ROD_PRESS + 2 * 4 * LINE  # Stop collar diameter, 4 lines past the rod's corners.
COLLAR_T = 2.0                          # Stop collar thickness on the rod stem.
CARRIER_TOP = HUB_LOW - 0.05            # Collar top at rest, 0.05 mm under the hub, which is the up stop.
ROD_BOT = CARRIER_TOP - SOCKET          # Rack rod bottom at rest, body frame: it overlaps the stem of the cup by SOCKET.
BTN_Z = LID_TOP + STROKE                # Button skirt bottom at rest, which lands on the lid at full press.
CEIL_Z = BTN_Z + BTN_CAV
ROD_TOP = CEIL_Z + SOCKET
TOP_SOCKET = SOCKET                     # Rod depth in the part on its top end.
if PULL_KNOB:
    BTN_D = NECK_D                      # The pour opening starts outside the neck.
    TOP_SOCKET = KNOB_SOCKET
    ROD_TOP = BTN_Z + KNOB_SOCKET       # The neck underside is at BTN_Z with the knob up, and lands on the lid.
PIN_Z = ROD_TOP - TOP_SOCKET / 2        # Pin height, body frame with the knob up: the middle of the socket.
SPRING_REST = CEIL_Z - (LID_TOP - SEAT_DEPTH)
SPRING_PRESSED = SPRING_REST - STROKE
TIP_Z = LID_TOP - TONGUE_ROOT - TONGUE_L  # Tongue tip height, body frame, with the root TONGUE_ROOT under the lid top.
NUB_HALF = (ROD_PLAY + TONGUE_BITE) * (RACK_PITCH / 2) / RACK_DEPTH  # Nub point above the tongue tip: its flanks match the teeth.
TONGUE_LEVER = TONGUE_L - NUB_HALF      # Root to the nub point, where the teeth push the tongue.
# Rack start, rod frame: a tooth valley sits under the nub point at rest, and the rack starts a pitch below it.
RACK_Z0 = TIP_Z + NUB_HALF - 1.5 * RACK_PITCH - ROD_BOT
RACK_TEETH = int(round((STROKE + 6.0) / RACK_PITCH))  # Whole teeth over the stroke plus 3 mm each way.
RACK_L = RACK_TEETH * RACK_PITCH
BED = 256.0

assert min(WALL, 4 * LINE) >= 2 * LINE, "a wall is thinner than two lines"


def coil_section():
    """Return the long and the short side of the coil section, and its torsion constant J = beta * a * b^3 (Roark)."""
    a, b = max((TS_OD - TS_ID) / 2, TS_COIL), min((TS_OD - TS_ID) / 2, TS_COIL)
    return a, b, (1 / 3 - 0.21 * b / a * (1 - (b / a) ** 4 / 12)) * a * b ** 3


def spring_rate():
    """Return the rate of the printed tube spring in N/mm. Printed parts vary, so test it.

    Each slot leaves a coil like the wire of a coil spring, twisted by the load: k = 4 G J / (pi D^3 n) per start.
    """
    d = (TS_OD + TS_ID) / 2
    return TS_STARTS * 4 * PETG_G * coil_section()[2] / (math.pi * d ** 3 * TS_TURNS)


def coil_strain():
    """Return the largest shear strain in the coils at full press, from Roark's stress in a twisted rectangle."""
    a, b, _ = coil_section()
    torque = spring_rate() * (PRELOAD + STROKE) / TS_STARTS * (TS_OD + TS_ID) / 4
    return torque * (3 * a + 1.8 * b) / (a ** 2 * b ** 2) / PETG_G


def rib_joint():
    """Return the height, body frame, where the three carrier ribs meet past the axis, under the rod stem."""
    return SIEVE_REST + SIEVE_T + (SIEVE_D / 2 - SKIRT_W) / math.tan(math.radians(RIB_LEAN))


def last_crest():
    """Return the press at which the nub point passes the last tooth crest on the way back up to rest."""
    point = TIP_Z + NUB_HALF - ROD_BOT  # The nub point in the rod frame at rest.
    return min(p for p in (RACK_Z0 + k * RACK_PITCH - point for k in range(RACK_TEETH + 1)) if p > 1e-6)


def tongue_bend():
    """Return the largest bend of the tongue at the nub point and at its free end, with the rod pushed to the tongue."""
    at_nub = TONGUE_BITE + ROD_PLAY
    # A cantilever loaded at the nub point turns there by 3 d / (2 L), and the end below it goes on straight.
    return at_nub, at_nub * (1 + 3 * NUB_HALF / (2 * TONGUE_LEVER))


def return_budget():
    """Return the spring force at the last tooth crest before rest, the force the tongue costs, and the flank angle.

    The tongue is a cantilever bent by TONGUE_BITE at the nub point, TONGUE_LEVER from its root.
    To push the nub up a flank at angle `flank` from the rod axis costs tip_force * tan(flank + atan(mu)),
    and the tongue's side push presses the rod on its guide, which costs mu * tip_force more.
    """
    tip_force = 3 * PETG_E * (TONGUE_W * TONGUE_T ** 3 / 12) * TONGUE_BITE / TONGUE_LEVER ** 3
    flank = math.atan(RACK_DEPTH / (RACK_PITCH / 2))
    climb = tip_force * (math.tan(flank + math.atan(TOOTH_MU)) + TOOTH_MU)
    # The spring also lifts the basket and the cocoa on it.
    have = spring_rate() * (PRELOAD + last_crest()) - SIEVE_LOAD if PRINT_SPRING else float("nan")
    return have, climb, math.degrees(flank)


def check_design():
    assert SIEVE_HOLE >= 2 * NOZZLE, "sieve holes this small close up"
    assert SIEVE_PITCH - SIEVE_HOLE >= 2 * LINE - 0.01, "sieve webs thinner than two lines"
    assert SHAPE_W < SIEVE_D - 4, "the shape is wider than the sieve area"
    shape_r = reach(Polygon(heart_points(SHAPE_W)))
    assert shape_r < COLLAR_ID / 2 - 0.5, f"the shape reaches {shape_r:.1f} mm, past the collar"
    name = STENCILS[STENCIL]
    assert FINEST[name] * shape_scale(name) >= 2 * LINE, f"the finest line of the {name} is under two lines wide: raise SHAPE_W"
    assert GROOVE_FLOOR >= 1.5, "too little body wall under the bayonet grooves"
    assert BAY_WALL - LUG_D - 0.2 >= 2 * LINE, "the body wall behind the grooves is thinner than two lines"
    assert HOP_D / 2 + GRIP_PROUD <= HOP_ID / 2 + BAY_WALL, "the grip ribs stick out past the bayonet band they stand on"
    if EAR_L > 0 and EAR_H > 0:
        assert FLANGE_D / 2 + EAR_L > EAR_IN + 4, "the ear tabs are under 4 mm deep: lengthen EAR_L"
    bite = COLLAR_OD / 2 + SNAP_BEAD - HOP_ID / 2
    assert 0.2 <= bite <= 0.5, f"the snap beads bite {bite:.2f} mm into the body groove: 0.2 to 0.5 holds and still comes off"
    assert BOT_WALL - SNAP_BEAD >= 3 * LINE, "the body wall behind the snap groove is thinner than three lines"
    assert BOT_WALL - (KEY_D - STENCIL_PLAY + 0.25) >= 2 * LINE, "the body wall behind the key slot is thinner than two lines"
    assert SNAP_Z + SNAP_FLAT / 2 + SNAP_BEAD < COLLAR_H, "the snap bead reaches past the collar top"
    assert KEY_H <= GUIDE_H + 0.01, "the key stands higher than the guide ring it leans on"
    assert KEY_H + 0.25 < SNAP_Z - SNAP_FLAT / 2 - SNAP_BEAD - 0.5, "the key slot reaches the snap groove"
    tab_strain = 1.5 * bite * COLLAR_W / SNAP_Z ** 2  # A cantilever from the flange to the bead: 3 d t / (2 L^2).
    assert tab_strain < 0.012, f"a snap tab strains {tab_strain * 100:.1f}% going in: thin COLLAR_W or lower SNAP_BEAD"
    assert TWIST > LUG_A + 4, "the twist is too short to move the lug past the entry slot"
    assert DROP_H >= 8, "the drop chamber is too low for an even cloud"
    if PULL_KNOB:
        sock = (ROD_SQ + 2 * KNOB_FIT) * math.sqrt(2)
        assert NECK_D >= sock + 2 * 4 * LINE, "the neck wall outside the socket corners is thinner than four lines"
        assert KNOB_D >= NECK_D + 12, "the knob lip is under 6 mm a side: too little to pull on"
        assert NECK_H >= 12, "under 12 mm of finger room under the knob head"
        assert KNOB_SOCKET <= NECK_H + KNOB_HEAD - 3, "the socket comes within 3 mm of the knob top"
        assert PIN_D / 2 + 1.5 <= KNOB_SOCKET / 2 <= NECK_H - PIN_D / 2 - 1.5, "the pin hole is not inside the neck"
        assert ROD_SQ - PIN_D >= 4 * LINE, "the rod beside the pin hole is thinner than two lines a side"
        teeth = STROKE / RACK_PITCH
        assert abs(teeth - round(teeth)) < 0.01, ("the stroke is not a whole number of teeth, so the tongue would rest bent on a "
                                                  "flank with the knob down: make STROKE a multiple of RACK_PITCH")
        assert NECK_D / 2 + 1 < HOP_ID / 2 - LID_FIT - 4 * LINE - 6, "the neck leaves under 5 mm of pour opening"
    else:
        assert SPRING_ID > ROD_D + 1, "the spring does not clear the rod's diagonal"
        assert SPRING_OD + 0.5 <= BTN_CAV_D and SPRING_OD + 0.5 <= SEAT_D, "the spring does not fit"
        assert SPRING_REST < SPRING_L, "no spring preload: shorten BTN_CAV or use a longer spring"
        assert SPRING_PRESSED > SPRING_SOLID + 0.5, "the spring goes solid before the button lands"
        assert ROD_TOP - BTN_Z + BTN_TOP - SOCKET > 0
        assert BTN_CAV_D > ROD_D + 2, "the rod's diagonal does not fit the button cavity"
        assert BTN_CAV > 3, "the spring is too short for this stroke"
        assert SEAT_D < HOP_D - 6, "the spring seat is wider than the lid"
        assert SPRING_ID > HUB_D + 1, "the hub does not fit inside the spring"
        if PRINT_SPRING:
            assert (TS_OD - TS_ID) / 2 >= 4 * LINE and TS_COIL >= 6 * LAYER - 0.01, "the spring coils are too thin to print"
            assert TS_SLOT >= 5 * LAYER, "the slots are so low that a sagging ceiling closes them"
            # Each layer, the slot ceiling moves on round the tube: that strip prints over air.
            assert LAYER * math.pi * TS_OD / TS_PITCH <= 1.4, "the slot ceilings overhang too far per layer: add a start or raise the coils"
            assert coil_strain() < 0.02, f"the coils twist {coil_strain() * 100:.1f}% at full press: add turns or lower the coils"
            have, climb, flank = return_budget()
            assert spring_rate() * PRELOAD > 1.5 * SIEVE_LOAD, "the spring cannot hold the full basket up at rest: raise PRELOAD"
            assert have >= 1.3 * climb, (f"the spring has {have:.1f} N at the last tooth but the tongue needs {climb:.1f} N to climb "
                                         f"a {flank:.0f} degree flank: raise PRELOAD or RACK_PITCH, or lower TONGUE_BITE")
    # The rack and the tongue.
    assert TONGUE_BITE < RACK_DEPTH, "the tongue bites deeper than the teeth"
    assert TONGUE_L >= 6, "a tongue under 6 mm is too stiff to flex"
    assert TONGUE_T >= 2 * LINE - 0.01, "the tongue is thinner than two lines"
    at_nub, at_end = tongue_bend()
    strain = 1.5 * at_nub * TONGUE_T / TONGUE_LEVER ** 2  # Cantilever bend: the maximum strain is 3 d t / (2 L^2).
    assert strain < 0.02, f"the tongue would strain {strain * 100:.1f}% per tooth: lengthen TONGUE_L or thin it"
    assert TONGUE_FLEX >= at_end + 0.3, (f"the tongue end swings {at_end:.2f} mm with the rod pushed to it, but its pocket "
                                         f"has {TONGUE_FLEX:.2f} mm: raise TONGUE_FLEX (and HUB_D) or lower TONGUE_BITE")
    pocket_x = ROD_SQ / 2 + ROD_PLAY + TONGUE_T + TONGUE_FLEX
    pocket_y = TONGUE_W / 2 + 0.6
    hub_x_at_pocket_corner = math.sqrt(max((HUB_D / 2) ** 2 - pocket_y ** 2, 0.0))
    assert hub_x_at_pocket_corner - pocket_x >= 2 * LINE, "the hub wall outside the tongue's pocket is thinner than two lines: raise HUB_D"
    assert TONGUE_L + TONGUE_ROOT + 1 <= LID_TOP - HUB_LOW, "the tongue is longer than the hub: raise HUB_DOWN"
    assert TIP_Z > CARRIER_TOP + RACK_PITCH, "the tongue tip at rest is too close to the carrier block"
    assert RACK_Z0 + RACK_L < ROD_TOP - ROD_BOT - TOP_SOCKET - 1, "the rack runs into the socket of the knob or button"
    # The cup and its stops.
    assert TRAVEL > 2 * RACK_PITCH, "the cup travels less than two teeth"
    assert SKIRT_W >= 2 * LINE - 0.01, "the basket wall is thinner than two lines"
    assert RIB_LEAN <= 45, "the carrier ribs lean more than 45 degrees and would need supports"
    assert rib_joint() + ROD_D / 2 + 2 < CARRIER_TOP - COLLAR_T - CARRIER_D / 2, (
        "the ribs meet too close under the stop collar: raise HOP_H or RIB_LEAN, or shorten STROKE")
    assert CARRIER_D < HUB_D - 1, "the stop collar is as wide as the lid hub it lands under"
    assert SIEVE_REST + SIEVE_T + SKIRT_H < HUB_BOT - 2, "the cup rim reaches the lid plug at rest"


def cyl(d, h, z=0.0):
    return Cylinder(d / 2, h, align=(Align.CENTER, Align.CENTER, Align.MIN)).translate(0, 0, z)


def rect(w, d, h, cx=0.0, cy=0.0, z=0.0):
    return Box(w, d, h, align=(Align.CENTER, Align.CENTER, Align.MIN)).translate(cx, cy, z)


# A disk cache of built parts in the native smlibpy format.
# A change to one setting rebuilds only the parts that use it.
# The key is the source of this script plus the values of the settings the part names.
CACHE_DIR = __import__("pathlib").Path(__file__).resolve().parent / ".cache"
USE_CACHE = True
SCRIPT_HASH = __import__("hashlib").sha256(__import__("pathlib").Path(__file__).read_bytes()).hexdigest()
KEYS = {}


def part_key(name, deps, builder, args=()):
    import hashlib
    import inspect
    import json
    g = globals()
    # The source of the whole script is in the key, because a builder calls helpers that its own source does not show.
    payload = json.dumps([name, SCRIPT_HASH, [g[d] for d in deps], list(args), NOZZLE, LINE, LAYER],
                         sort_keys=True, default=str)
    return hashlib.sha256(payload.encode()).hexdigest()[:16]


def cached(name, deps, builder, *args):
    """Build a part through the cache, with one .smb file per key under .cache/."""
    from smlibpy import load, save
    key = part_key(name, deps, builder, args)
    KEYS[name] = key
    f = CACHE_DIR / f"{name}-{key}.smb"
    if USE_CACHE and f.exists():
        return load(str(f))
    shape = builder(*args)
    if USE_CACHE:
        CACHE_DIR.mkdir(exist_ok=True)
        save(shape, str(f), ascii=False)
    return shape


def rounded(p, edges, r, what):
    """Fillet the edges only when the result is one valid solid, and leave them sharp if not."""
    if not edges:
        return p
    try:
        out = p.fillet(edges, r)
        if out.is_valid() and len(out.solids()) == 1:
            return out
        print(f"{what}: round left sharp, the fillet made an invalid solid")
    except Exception as e:
        print(f"{what}: round left sharp: {e}")
    return p


def smallest_circles(p, z0, z1):
    """Return the circle edges with the smallest radius among those with their centre between z0 and z1.

    The CadQuery version of this model chose these edges, so the port keeps the same printed geometry.
    """
    cs = [e for e in p.edges() if e.geom_type == "circle" and z0 - 0.1 <= e.center().z <= z1 + 0.1]
    if not cs:
        return []
    r = min(e.radius for e in cs)
    return [e for e in cs if abs(e.radius - r) < 1e-6]


def hex_points(r_max, pitch):
    pts = []
    rows = int(r_max / (pitch * math.sqrt(3) / 2)) + 1
    for j in range(-rows, rows + 1):
        y = j * pitch * math.sqrt(3) / 2
        off = pitch / 2 if j % 2 else 0.0
        for i in range(-int(r_max / pitch) - 2, int(r_max / pitch) + 3):
            x = i * pitch + off
            if math.hypot(x, y) <= r_max:
                pts.append((x, y))
    return pts


def rack_profile():
    """Return the sawtooth teeth as (x, z) points in the rod frame, cut into the +X face."""
    face = ROD_SQ / 2
    n = RACK_TEETH
    pts = [(face + 1.0, RACK_Z0)]
    for k in range(n):
        z = RACK_Z0 + k * RACK_PITCH
        pts += [(face + 0.001, z), (face - RACK_DEPTH, z + RACK_PITCH / 2)]
    pts += [(face + 0.001, RACK_Z0 + n * RACK_PITCH), (face + 1.0, RACK_Z0 + n * RACK_PITCH)]
    return pts


def heart_points(w, n=120):
    s = w / 32.0
    pts = []
    for k in range(n):
        t = 2 * math.pi * k / n
        x = 16 * math.sin(t) ** 3
        y = 13 * math.cos(t) - 5 * math.cos(2 * t) - 2 * math.cos(3 * t) - math.cos(4 * t)
        pts.append((x * s, y * s))
    ys = [p[1] for p in pts]
    mid = (max(ys) + min(ys)) / 2
    return [(x, y - mid) for x, y in pts]


# The other stencil shapes, drawn about 46 mm wide. A cut-out with an island in it, such as the counter of
# the 0 or the bear's eyes, holds the island with bridges b wide; the stencil stays one part.

def bridge(a, b, w):
    return Stroke(Line(a, b), w, ends="flat")


def year_2027(b):
    """Return the year in block digits 3.6 mm thick. The 0 has a bridge at the top and the bottom."""
    s, w, h, pitch = 3.6, 11.0, 20.0, 12.8
    cx, cy = w / 2 - s / 2, h / 2 - s / 2  # The centerline box of a digit.
    two = Stroke(Wire([ThreePointArc((-cx, cy - cx), (0, cy), (cx, cy - cx)), Line((cx, cy - cx), (-cx, -cy)),
                       Line((-cx, -cy), (cx, -cy))]), s)
    zero = Slot(h, w, rotation=90) - Slot(h - 2 * s, w - 2 * s, rotation=90)
    zero -= bridge((0, h / 2 + 1), (0, h / 2 - s - 1), b) + bridge((0, -h / 2 - 1), (0, -h / 2 + s + 1), b)
    seven = Stroke(Polyline((-cx, cy), (cx, cy), (-1.2, -cy)), s)
    return (two.translate(-1.5 * pitch, 0) + zero.translate(-0.5 * pitch, 0) + two.translate(0.5 * pitch, 0)
            + seven.translate(1.5 * pitch, 0))


def bear_face(b):
    """Return a bear's head with ears. The eyes hang on the muzzle, the muzzle on the chin and two whiskers."""
    head = Circle(16).translate(0, -2) + Circle(6.5).translate(-12.5, 11) + Circle(6.5).translate(12.5, 11)
    eyes = Circle(2.3).translate(-5.5, 1.5) + Circle(2.3).translate(5.5, 1.5)
    muzzle = Ellipse(7.5, 5.8).translate(0, -7.5)
    nose = Ellipse(3.2, 2.2).translate(0, -5.2)
    mouth = (Stroke(Wire([Line((0, -6.5), (0, -9)), ThreePointArc((0, -9), (-1.6, -10.4), (-3.2, -9.2))]), 1.2)
             + Stroke(ThreePointArc((0, -9), (1.6, -10.4), (3.2, -9.2)), 1.2))
    head -= bridge((-5.5, 1.5), (-5.5, -5), b) + bridge((5.5, 1.5), (5.5, -5), b) + bridge((0, -7.5), (0, -20), b)
    head -= bridge((-5, -8.5), (-18, -9.5), b) + bridge((5, -8.5), (18, -9.5), b)
    return head - eyes - (muzzle - nose - mouth)


def smiling_face(b):
    """Return a round face that winks and grins with its tongue out. Each island hangs on a ray out of the face."""
    face = Circle(24)
    eye = Ellipse(3.0, 4.2).translate(-8, 8)
    wink = Stroke(ThreePointArc((4, 7), (8.5, 10), (13, 7)), 2.6)
    grin = ArcSlot(14, 4.2, 150, rotation=195).translate(0, 4)
    tongue = Circle(4).translate(4.5, -11.5) - Stroke(Line((4.5, -9.5), (4.5, -13)), 1.2)
    grin_ends = [(14 * math.cos(math.radians(a)), 4 + 14 * math.sin(math.radians(a))) for a in (195, 345)]
    for x, y in [(-8, 8), (8.5, 10)] + grin_ends:
        d = math.hypot(x, y - 4)  # Out along the radius from the middle of the grin.
        face -= bridge((x, y), (x + x / d * 30, y + (y - 4) / d * 30), b)
    return face - eye - wink - grin - tongue


def euro_sign(b):
    """Return the euro sign: an open ring and two bars. It has no islands."""
    bars = Stroke(Line((-24, 3.4), (6, 3.4)), 3.4) + Stroke(Line((-24, -3.4), (6, -3.4)), 3.4)
    return ArcSlot(17, 5.0, 280, rotation=40) + bars


STENCILS = ["heart", "2027", "bear", "smile", "euro"]
SHAPES = {"2027": year_2027, "bear": bear_face, "smile": smiling_face, "euro": euro_sign}
FINEST = {"heart": SHAPE_W, "2027": 3.6, "bear": 1.2, "smile": 1.2, "euro": 3.4}  # The thinnest line of each drawing.


def reach(sketch):
    """Return how far the sketch reaches from the origin, from points along its edges."""
    return max(math.hypot(p.x, p.y) for e in sketch.edges() for p in (e.point_at(i / 48) for i in range(49)))


def centred(sketch):
    bb = sketch.bbox()
    return sketch.translate(-(bb.min.x + bb.max.x) / 2, -(bb.min.y + bb.max.y) / 2)


def shape_scale(name):
    """Return the scale of a drawing, so that it reaches as far as the heart of SHAPE_W."""
    if name == "heart":
        return 1.0
    return reach(Polygon(heart_points(SHAPE_W))) / reach(centred(SHAPES[name](BRIDGE)))


def stencil_cut(name):
    """Return the cut-out of a stencil as a sketch, centred, with bridges BRIDGE wide after the scale."""
    if name == "heart":
        return Polygon(heart_points(SHAPE_W))
    f = shape_scale(name)
    return centred(SHAPES[name](BRIDGE / f)).scale(f)


# Parts, each in the use frame.

def sector(r0, r1, a0, a1, h, z):
    """Return a ring sector from radius r0 to r1 and angle a0 to a1 in degrees, h high from z."""
    k = 24
    pts = [(0.0, 0.0)] + [(2 * r1 * math.cos(math.radians(a0 + (a1 - a0) * i / k)),
                           2 * r1 * math.sin(math.radians(a0 + (a1 - a0) * i / k))) for i in range(k + 1)]
    wedge = Polygon(pts).translate(0, 0, z - 1).extrude(h + 2)
    ring = cyl(2 * r1, h, z) - cyl(2 * r0, h + 2, z - 1) if r0 > 0 else cyl(2 * r1, h, z)
    return ring & wedge


SHAPE_SRC = "".join(inspect.getsource(f) for f in (heart_points, bridge, stencil_cut, shape_scale, *SHAPES.values()))
STENCIL_DEPS = ["STENCIL_T", "COLLAR_OD", "COLLAR_ID", "COLLAR_H", "FLANGE_D", "HOP_ID", "SHAPE_W", "BRIDGE", "SHAPE_SRC", "LUG_H", "LUG_D", "LUG_A",
                "LOCK_Z", "TWIST", "CAP_DROP", "BAY_ANGLES", "EAR_L", "EAR_W", "EAR_H", "BAY_WALL"]


def stencil(name=None):
    name = STENCILS[STENCIL] if name is None else name
    return cached("stencil" if name == STENCILS[STENCIL] else f"stencil_{name}", STENCIL_DEPS, stencil_build, name)


def stencil_build(name):
    """Return the stencil, snapped in: a grip flange with the cut-out shape, and a low collar with two tall snap tabs and a key.

    The flange is as wide as the tube, with notches round its edge and two ears with lips for the fingers.
    Slots free a tab of the collar above each ear. The bead on it clicks into the groove of the body bore.
    The key at +Y fits a slot in the body rim, so the shape points one way only.
    """
    st = cyl(FLANGE_D, STENCIL_T, -STENCIL_T)
    for k in range(18):
        a = 2 * math.pi * (k + 0.5) / 18
        st -= cyl(2.0, STENCIL_T + 2, -STENCIL_T - 1).translate(FLANGE_D / 2 * math.cos(a), FLANGE_D / 2 * math.sin(a), 0)
    if EAR_L > 0:
        # Two ears at +X and -X, as thin as the flange. With EAR_H, each gets a solid lip outside the body and its grip ribs.
        # The outer corners are rounded with 7 mm, so a wide ear ends in a straight lip.
        tip, rc = FLANGE_D / 2 + EAR_L, min(7.0, EAR_W / 2, EAR_L - 1.0)
        for a in (0, 180):
            h = STENCIL_T + EAR_H
            ear = rect(tip - rc - FLANGE_D / 2 + 2, EAR_W, h, (FLANGE_D / 2 - 2 + tip - rc) / 2, 0, -STENCIL_T)
            if EAR_W > 2 * rc:
                ear += rect(rc, EAR_W - 2 * rc, h, tip - rc / 2, 0, -STENCIL_T)
            for y in (-1, 1):
                ear += cyl(2 * rc, h, -STENCIL_T).translate(tip - rc, y * (EAR_W / 2 - rc), 0)
            # Under the body the ear stays as thin as the flange, with 1 mm of room to the grip ribs.
            # A flat inner face keeps the tab corners square.
            if EAR_H > 0:
                ear -= rect(2 * EAR_IN, EAR_W + 2, h + 2, 0, 0, 0.0)
            st += ear.rotate(Z, a)
    # The collar is a low guide ring. Only at the two tabs does it go up to the bead.
    ring = cyl(COLLAR_OD, COLLAR_H + 0.01, -0.01) - cyl(COLLAR_ID, COLLAR_H + 2, -1)
    low = min(GUIDE_H, COLLAR_H)
    st += ring & cyl(COLLAR_OD + 2, low + 1, -1)
    for a in (0, 180):
        st += (ring & rect(8, SNAP_TAB_W + SNAP_SLOT, COLLAR_H + 2, COLLAR_OD / 2 - 2, 0, -1)).rotate(Z, a)
    if SNAP_ROOT > 0:
        ci = COLLAR_ID / 2
        st += Polygon((ci - SNAP_ROOT, -0.01), (ci + 0.1, -0.01), (ci + 0.1, SNAP_ROOT)).on(Plane.XZ).revolve(Z)
    st -= stencil_cut(name).translate(0, 0, -STENCIL_T - 1).extrude(STENCIL_T + 2)
    rc = COLLAR_OD / 2
    # The bead: a ring with 45 degree flanks, kept only on the two tabs.
    zc, b, f = SNAP_Z, SNAP_BEAD, SNAP_FLAT
    bead = Polygon((rc - 0.2, zc - f / 2 - b - 0.2), (rc + b, zc - f / 2), (rc + b, zc + f / 2),
                   (rc - 0.2, zc + f / 2 + b + 0.2)).on(Plane.XZ).revolve(Z)
    half = math.degrees((SNAP_TAB_W / 2 - 0.3) / rc)
    slot_z = 4 * LAYER + SNAP_SLOT / 2  # The slots stop four layers above the flange, with a round end.
    for a in (0, 180):
        st += (bead & sector(rc - 1, rc + b + 1, a - half, a + half, 2 * b + f + 1, zc - b - f / 2 - 0.5))
        for y in (-1, 1):
            cy = y * (SNAP_TAB_W + SNAP_SLOT) / 2
            slot = rect(COLLAR_W + 3, SNAP_SLOT, COLLAR_H, rc - COLLAR_W / 2, cy, slot_z)
            slot += Cylinder(SNAP_SLOT / 2, COLLAR_W + 3).rotate(Y, 90).translate(rc - COLLAR_W / 2, cy, slot_z)
            st -= slot.rotate(Z, a)
    # The key at +Y: a block on the collar, from the flange up.
    st += rect(KEY_W, KEY_D + 0.3, KEY_H + 0.01, 0, rc + KEY_D / 2 - 0.15, -0.01)
    return st


def sieve_holes(r_max):
    """Return a hex grid of holes over the floor, each hole fully inside r_max."""
    return [(x, y) for x, y in hex_points(r_max, SIEVE_PITCH) if math.hypot(x, y) <= r_max - SIEVE_HOLE / 2 - LINE]


def holed_disc(d, pts):
    """Return a disc of diameter d and thickness SIEVE_T with a hole at each point.

    The holes go out of the 2D outline before the extrusion, which is two times faster than solid cuts.
    """
    sk = Circle(d / 2) - [Circle(SIEVE_HOLE / 2).translate(x, y, 0) for x, y in pts]
    return sk.extrude(SIEVE_T)


SHELL_DEPS = ["HOP_D", "HOP_ID", "HOP_H", "WALL", "GRIP_RIBS", "GRIP_D", "GRIP_PROUD", "CAP_DROP",
              "BAY_WALL", "BAY_H", "GROOVE_FLOOR", "GROOVE_H", "LUG_D", "LUG_A", "TWIST", "DETENT", "BAY_ANGLES", "BODY_Z"]
SIEVE_DEPS = ["SIEVE_D", "SIEVE_T", "SIEVE_HOLE", "SIEVE_PITCH", "SKIRT_H", "SKIRT_W", "RIB_W", "RIB_D",
              "CARRIER_D", "COLLAR_T", "CARRIER_TOP", "RIB_LEAN", "ROD_D", "SIEVE_REST", "SOCKET", "ROD_SQ", "ROD_PRESS"]


def bayonet_grooves():
    """Return the three L groove cutters for a bayonet band whose rim is at z = 0 and which goes up from it."""
    ri = HOP_ID / 2
    r1 = ri + LUG_D + 0.2
    half = LUG_A / 2 + 2
    cut = None
    for a in BAY_ANGLES:
        g = sector(ri - 1, r1, a - half, a + half, GROOVE_FLOOR + GROOVE_H + 1, -1)
        g += sector(ri - 1, r1, a - half, a + TWIST + half, GROOVE_H, GROOVE_FLOOR)
        cut = g if cut is None else cut + g
    return cut


def bayonet_bumps():
    """Return the click bumps on the groove floors, just past the entry slots, in the frame of bayonet_grooves()."""
    ri = HOP_ID / 2
    r1 = ri + LUG_D + 0.2
    half = LUG_A / 2 + 2
    bumps = [sector(ri - 0.01, r1 + 0.01, a + half + 1, a + half + 4, DETENT + 0.01, GROOVE_FLOOR - 0.01) for a in BAY_ANGLES]
    return bumps[0] + bumps[1] + bumps[2]


def bayonet_lugs(r_in):
    """Return the three locked lugs on a collar of radius r_in, in the frame of bayonet_grooves() with a CAP_DROP gap."""
    lugs = [sector(r_in - 0.2, HOP_ID / 2 + LUG_D - 0.2, a + TWIST - LUG_A / 2, a + TWIST + LUG_A / 2, LUG_H, LOCK_Z)
            for a in BAY_ANGLES]
    return (lugs[0] + lugs[1] + lugs[2]).translate(0, 0, -CAP_DROP)


def top_frame(shape, zt):
    """Turn a bayonet shape from the bottom frame upside down, onto a rim at zt."""
    return shape.rotate(X, 180).translate(0, 0, zt)


def shell_build():
    """Return the body in the use frame: the tube, a band at each end and the grip ribs.

    The top band is thick, for the bayonet grooves of the lid. The tube rim is CAP_DROP under the lid plate,
    so the lid lugs can lift over the click bumps.
    The bottom band is only a little thicker than the tube: its bore has the groove that the stencil's snap tabs click
    into, and a slot in the rim for the stencil's key. 45 degree faces join the bands to the tube.
    """
    zt = BODY_Z + HOP_H - CAP_DROP
    ri, ro, rb = HOP_ID / 2, HOP_D / 2, HOP_ID / 2 + BAY_WALL
    rs = ri + BOT_WALL
    b = cyl(HOP_D, zt)
    b += Polygon((ro - 0.5, 0), (rs, 0), (rs, BOT_H), (ro - 0.5, BOT_H + rs - ro + 0.5)).on(Plane.XZ).revolve(Z)
    b += Polygon((ro - 0.5, zt), (rb, zt), (rb, zt - BAY_H), (ro - 0.5, zt - BAY_H - rb + ro - 0.5)).on(Plane.XZ).revolve(Z)
    if GRIP_RIBS > 0:
        # Round vertical rods half sunk into the tube wall. They start on the bed, at the body rim,
        # and end under the top band, which is wider.
        rc = ro - GRIP_D / 2 + GRIP_PROUD
        z0, z1 = 0.0, zt - BAY_H + 0.01
        for k in range(GRIP_RIBS):
            a = 2 * math.pi * (k + 0.5) / GRIP_RIBS
            b += cyl(GRIP_D, z1 - z0, z0).translate(rc * math.cos(a), rc * math.sin(a), 0)
    b -= cyl(HOP_ID, zt + 2, -1)  # The bore, open at both ends: the cocoa cup slides in it.
    # The lid's L grooves at the top: an entry slot in from the rim, then a leg along the twist.
    b -= top_frame(bayonet_grooves(), zt)
    if DETENT > 0:
        b += top_frame(bayonet_bumps(), zt)
    # The snap groove in the bottom of the bore: 45 degree flanks, and a flat a little longer than the bead's.
    zc, g, f = SNAP_Z, SNAP_BEAD, SNAP_FLAT + 0.28
    b -= Polygon((ri - 0.2, zc - f / 2 - g - 0.2), (ri + g, zc - f / 2), (ri + g, zc + f / 2),
                 (ri - 0.2, zc + f / 2 + g + 0.2)).on(Plane.XZ).revolve(Z)
    # A lead-in chamfer at the rim, which bends the tabs in as the stencil goes up.
    b -= Polygon((ri - 0.2, -0.2), (ri + 0.6, -0.2), (ri - 0.2, 0.6)).on(Plane.XZ).revolve(Z)
    # The key slot at +Y, in from the rim, with 0.25 mm of room round the key.
    b -= rect(KEY_W + 0.5, 4.0, KEY_H + 0.25 + 1, 0, COLLAR_OD / 2 + KEY_D + 0.25 - 2.0, -1)
    return b


def body():
    """Return the body: one tube from the coffee cup to the lid."""
    return cached("shell", SHELL_DEPS, shell_build)


def body_plain():
    """Return the body for the checks. The body has no holes now, so it is the same part."""
    return body()


def sieve_build(holes=True):
    """Return the sieve basket on z = 0, at rest height in its own frame.

    The basket is a holed floor with a tall wall, so it holds the cocoa.
    Three ribs go from the wall up and in, and meet under the rod stem, so no block of plastic carries the rod.
    The ribs lean RIB_LEAN from vertical, and a collar on the stem is the stop under the lid hub. It prints with no supports.
    """
    r_out = SIEVE_D / 2
    r_in = r_out - SKIRT_W
    top = CARRIER_TOP - SIEVE_REST
    pts = sieve_holes(r_in) if holes else []
    s = holed_disc(SIEVE_D, pts)
    s += cyl(SIEVE_D, SKIRT_H + 0.1, SIEVE_T - 0.1) - cyl(2 * r_in, SKIRT_H + 2, SIEVE_T - 1)
    # The three ribs meet past the axis at the joint, and each layer of a rib rests on the one under it.
    joint = rib_joint() - SIEVE_REST
    # Each rib ends half a rib width past the axis with a blunt face, not a feather edge.
    tail = RIB_W / 2
    rib = Polygon((r_in - RIB_D, SIEVE_T - 0.1), (r_in + 0.5, SIEVE_T - 0.1), (0.5, joint), (-tail, joint),
                  (-tail, joint - (RIB_D - tail) / math.tan(math.radians(RIB_LEAN))))
    rib = rib.on(Plane.XZ.offset(-RIB_W / 2)).extrude(RIB_W)
    for k in range(3):
        s += rib.rotate(Z, 90 + 120 * k)
    # A 45 degree cone grows from the joint, where the ribs cover a disc as wide as a rib, out to the rod's corners.
    r0, r1 = RIB_W / 2, ROD_D / 2
    cone = Polygon((0, joint - 0.3), (r0, joint - 0.3), (r1, joint - 0.3 + r1 - r0), (0, joint - 0.3 + r1 - r0)).on(Plane.XZ).revolve(Z)
    s += cone & rect(ROD_SQ, ROD_SQ, r1 - r0 + 2, 0, 0, joint - 1.3)  # Cut to the rod's square, so no ledge stands out past the stem.
    # The rod stem goes on up from the cone to the stop collar, where the rack rod takes over.
    stem_z = joint - 0.3 + r1 - r0 - 0.2
    s += rect(ROD_SQ, ROD_SQ, top - stem_z, 0, 0, stem_z)
    # The stop collar lands under the lid hub at the top of the travel, with a 45 degree cone under it.
    cr = CARRIER_D / 2
    s += Polygon((0, top - COLLAR_T - cr), (cr, top - COLLAR_T), (cr, top), (0, top)).on(Plane.XZ).revolve(Z)
    return s


CUP_DEPS = SIEVE_DEPS + ["RACK_PITCH", "RACK_DEPTH", "RACK_Z0", "RACK_TEETH", "ROD_TOP", "ROD_BOT", "BODY_Z", "PULL_KNOB", "PIN_D",
                         "PIN_Z"]


def cup_build():
    """Return the cocoa cup on z = 0: the sieve basket and the rod as one part.

    The rack teeth print upright, with their down flank 34 degrees from vertical.
    """
    return sieve_build() + rod().translate(0, 0, -(BODY_Z + SIEVE_REST))


def cup(press=0.0):
    """Return the cocoa cup in the use frame. The press moves it down."""
    return cached("cup", CUP_DEPS, cup_build).translate(0, 0, BODY_Z + SIEVE_REST - press)


def cup_plain(press=0.0):
    """Return the cup with no holes, for the checks and the drawing."""
    return (cached("sieve-plain", SIEVE_DEPS, sieve_build, False).translate(0, 0, BODY_Z + SIEVE_REST - press)
            + rod(press))


def tongue_solid():
    """Return the striker tongue in the body frame: a finger that hangs from the hub top on the +X side.

    Its body is just outside the guide hole.
    A 45 degree nub at the free end reaches ROD_PLAY + TONGUE_BITE inward, so only the nub rides the teeth.
    """
    x_body = ROD_SQ / 2 + ROD_PLAY
    reach = ROD_PLAY + TONGUE_BITE
    half = NUB_HALF  # The nub flanks have the slope of the tooth flanks, so the nub sits in a valley.
    finger = rect(TONGUE_T, TONGUE_W, TONGUE_L + 0.5, x_body + TONGUE_T / 2, 0, TIP_Z)
    nub = Polygon((x_body + 0.01, TIP_Z), (x_body - reach, TIP_Z + half), (x_body + 0.01, TIP_Z + 2 * half))
    # A gusset on the flex side rounds the root, so the bend does not start at a sharp corner.
    x_out, root = x_body + TONGUE_T, TIP_Z + TONGUE_L
    gusset = Polygon((x_out - 0.01, root - ROOT_R), (x_out - 0.01, root + 0.01), (x_out + ROOT_R, root + 0.01))
    side = Plane.XZ.offset(-TONGUE_W / 2)
    return finger + nub.on(side).extrude(TONGUE_W) + gusset.on(side).extrude(TONGUE_W)


def lid(with_tongue=True):
    """Return the lid in the use frame. It locks into the body top with a bayonet, the same as the stencil below."""
    rb = HOP_ID / 2 + BAY_WALL
    plate = cyl(2 * rb, LID_T, HOP_H)
    plug_od = HOP_ID - 2 * LID_FIT
    plug = cyl(plug_od, LID_PLUG, HUB_BOT) - cyl(plug_od - 2 * 4 * LINE, LID_PLUG + 2, HUB_BOT - 1)
    hub = cyl(HUB_D, HUB_TOP - HUB_LOW, HUB_LOW)
    l = plate + plug + hub + top_frame(bayonet_lugs(plug_od / 2), HOP_H - CAP_DROP)
    if not PULL_KNOB:  # The spring seat. With the knob the lid top is flat, and the knob lands on it.
        l -= cyl(SEAT_D, SEAT_DEPTH + 1, LID_TOP - SEAT_DEPTH) - cyl(HUB_D, SEAT_DEPTH + 3, LID_TOP - SEAT_DEPTH - 1)
    sq = ROD_SQ + 2 * ROD_PLAY
    l -= rect(sq, sq, HUB_TOP - HUB_LOW + 2, 0, 0, HUB_LOW - 1)
    # The pocket the tongue swings in goes from the guide hole out through the tongue and its flex room.
    # It is a little wider than the tongue, and it goes from below the tip up to the root.
    x_in, x_out = ROD_SQ / 2 + ROD_PLAY - 0.01, ROD_SQ / 2 + ROD_PLAY + TONGUE_T + TONGUE_FLEX
    l -= rect(x_out - x_in, TONGUE_W + 1.2, TONGUE_L + 1.0, (x_in + x_out) / 2, 0, TIP_Z - 1.0)
    if POUR_ANGLE > 0:
        # The pour opening: an arc on the -X side, between the knob neck or the button and the plug.
        r0, r1 = max(BTN_D, HUB_D) / 2 + 1.0, HOP_ID / 2 - LID_FIT - 4 * LINE - 1.0
        l -= sector(r0, r1, 180 - POUR_ANGLE / 2, 180 + POUR_ANGLE / 2, LID_T + 2, HOP_H - 1)
    if with_tongue:
        l += tongue_solid()
    if LID_R > 0 and not PULL_KNOB:  # The hub top stands in the spring seat; with the knob it is flush.
        l = rounded(l, smallest_circles(l, LID_TOP, LID_TOP), LID_R, "lid")
    # Grip notches round the plate edge, cut after the round so it does not pick their small arcs.
    for k in range(18):
        a = 2 * math.pi * (k + 0.5) / 18
        l -= cyl(2.0, LID_T + 2, HOP_H - 1).translate(rb * math.cos(a), rb * math.sin(a), 0)
    return l.translate(0, 0, BODY_Z)


def rod(press=0.0):
    """Return the square rod, straight, with the rack on its +X face. Its bottom goes into the basket carrier."""
    r = rect(ROD_SQ, ROD_SQ, ROD_TOP - ROD_BOT)
    r -= Polygon(rack_profile()).on(Plane.XZ.offset(-(ROD_SQ / 2 + 1))).extrude(ROD_SQ + 2)
    if PULL_KNOB:  # The cross hole for the pin, along Y, so it does not cut the rack face.
        r -= Cylinder(PIN_D / 2, ROD_SQ + 2).rotate(X, 90).translate(0, 0, PIN_Z - ROD_BOT)
    return r.translate(0, 0, BODY_Z + ROD_BOT - press)


def button(press=0.0):
    b = cyl(BTN_D, BTN_CAV + BTN_TOP) - cyl(BTN_CAV_D, BTN_CAV + 1, -1)
    sq = ROD_SQ + 2 * ROD_PRESS
    b -= rect(sq, sq, SOCKET + 0.5, 0, 0, BTN_CAV - 0.5)
    top = BTN_CAV + BTN_TOP
    b = b.fillet([e for e in b.edges() if e.geom_type == "circle" and abs(e.center().z - top) < 0.01], 2.0)
    b -= Sphere(30).translate(0, 0, top + 30 - 1.0)  # A shallow finger dimple.
    return b.translate(0, 0, BODY_Z + BTN_Z - press)


def knob(press=0.0):
    """Return the push-pull knob: a slim neck that lands on the lid hub, and a flat disc with a lip for the fingers.

    The rod goes KNOB_SOCKET into the neck, and a piece of filament through the cross hole pins it, so a pull cannot slip it off.
    It prints upside down, on the head.
    """
    top = NECK_H + KNOB_HEAD
    k = cyl(NECK_D, NECK_H + 0.01) + cyl(KNOB_D, KNOB_HEAD, NECK_H)
    circles = [e for e in k.edges() if e.geom_type == "circle"]
    # A round under the lip and where the neck meets the head, and a chamfer on the top edge, which is on the bed.
    k = k.fillet([e for e in circles if abs(e.center().z - NECK_H) < 0.02], min(1.5, KNOB_HEAD / 2 - 0.1))
    k = k.chamfer([e for e in k.edges() if e.geom_type == "circle" and abs(e.center().z - top) < 0.01], min(0.8, KNOB_HEAD / 4))
    sq = ROD_SQ + 2 * KNOB_FIT
    k -= rect(sq, sq, KNOB_SOCKET + 0.5, 0, 0, -0.5)
    k -= Cylinder(PIN_D / 2, NECK_D + 2).rotate(X, 90).translate(0, 0, KNOB_SOCKET / 2)
    return k.translate(0, 0, BODY_Z + BTN_Z - press)


def tube_spring(length=None):
    """Return the tube spring on z = 0: a tube with TS_STARTS helical slots, each with round ends.

    With a length, the slots get lower to show it compressed.
    Under 0.3 mm the slot stays 0.3 and the coils get lower instead, so the length is still right.
    """
    length = SPRING_L if length is None else length
    slot = max(0.3, TS_SLOT - (SPRING_L - length) / TS_GAPS)
    coil = (length - 2 * TS_END - slot) / TS_GAPS - slot
    pitch = TS_STARTS * (coil + slot)
    rm, w = (TS_OD + TS_ID) / 4, (TS_OD - TS_ID) / 2 + 2
    z0 = TS_END + slot / 2
    cut = sweep(Rectangle(w, slot), Helix(pitch, TS_TURNS * pitch, rm, center=(0, 0, z0)))
    for z in (z0, z0 + TS_TURNS * pitch):  # Whole turns, so both ends are at the same angle.
        cut += Cylinder(slot / 2, w).rotate(Y, 90).translate(rm, 0, z)
    tube = cyl(TS_OD, length) - cyl(TS_ID, length + 2, -1)
    for k in range(TS_STARTS):
        tube -= cut.rotate(Z, 360 / TS_STARTS * k)
    return tube


SPRING_DEPS = ["TS_OD", "TS_ID", "TS_STARTS", "TS_TURNS", "TS_COIL", "TS_SLOT", "TS_END", "SPRING_L"]


def spring(press=0.0):
    length = SPRING_REST - press
    return cached("spring", SPRING_DEPS, tube_spring, length).translate(0, 0, BODY_Z + LID_TOP - SEAT_DEPTH)


FIXED = {}


def parts(press=0.0):
    """Return all parts in the use frame. The parts that the press does not move build once per run."""
    for name, fn in (("stencil", stencil), ("body", body), ("lid", lid)):
        if name not in FIXED:
            FIXED[name] = fn()
    ps = {"stencil": FIXED["stencil"], "body": FIXED["body"], "lid": FIXED["lid"],
          "cup": cup(press)}
    if PULL_KNOB:
        ps["knob"] = knob(press)
        return ps
    ps["button"] = button(press)
    if PRINT_SPRING:
        ps["spring"] = spring(press)
    return ps


def build():
    """Return the assembly at rest as a list of separate parts."""
    check_design()
    return list(parts().values())


def drawing_shapes():
    """Return the assembly for the Drawing view of the configurator, with a sieve with no holes.

    The hidden-line step over the 1,000 sieve holes took minutes a view.
    """
    ps = parts()
    ps["cup"] = cup_plain()
    return list(ps.values())


def device():
    """Return the cup, and the bought spring when there is one, for the ghost view."""
    cup = (cyl(CUP_D, CUP_H, -CUP_H) - cyl(CUP_D - 6, CUP_H, -CUP_H + 4)).translate(0, 0, -STENCIL_T - 3.0)
    if PRINT_SPRING or PULL_KNOB:
        return cup
    z = BODY_Z + LID_TOP - SEAT_DEPTH
    return cup + (cyl(SPRING_OD, SPRING_REST, z) - cyl(SPRING_OD - 1.6, SPRING_REST + 2, z - 1))


def features():
    zb = BODY_Z
    f = {
        "Stencil shape": {"at": (0, 0, -STENCIL_T - 0.5), "normal": (0, 0, -1), "params": ["STENCIL", "SHAPE_W"]},
        "Stencil flange": {"at": (FLANGE_D / 2 - 1.5, 0, -STENCIL_T - 0.5), "normal": (0, 0, -1),
                           "params": ["STENCIL_T", "STENCIL_PLAY", "COLLAR_W"]},
        "Snap fit": {"at": (HOP_ID / 2 + BOT_WALL + 0.5, 0, SNAP_Z), "normal": (1, 0, 0),
                     "params": ["SNAP_BEAD", "SNAP_TAB_W", "BOT_WALL", "KEY_W"]},
        "Bayonet": {"at": (HOP_ID / 2 + BAY_WALL + 0.5, 0, zb + HOP_H - CAP_DROP - BAY_H / 2), "normal": (1, 0, 0),
                    "params": ["LUG_H", "LUG_D", "LUG_A", "LOCK_Z", "TWIST", "BAY_WALL", "DETENT"]},
        "Drop chamber": {"at": (HOP_D / 2 + 0.5, 0, zb - DROP_H / 2), "normal": (1, 0, 0), "params": ["DROP_H"]},
        "Body tube": {"at": (HOP_D / 2 + 0.5, 0, zb + HOP_H / 2), "normal": (1, 0, 0),
                      "params": ["HOP_H", "WALL", "SIEVE_PLAY", "GRIP_RIBS"]},
        "Pour opening": {"at": (-(max(BTN_D, HUB_D) / 2 + HOP_ID / 2) / 2, 0, zb + LID_TOP + 0.5), "normal": (0, 0, 1),
                         "params": ["POUR_ANGLE"]},
        "Lid": {"at": (HOP_D / 2 - 4, 0, zb + LID_TOP + 0.5), "normal": (0, 0, 1),
                "params": ["LID_T", "LID_PLUG", "LID_FIT", "HUB_D", "HUB_DOWN"]},
        "Button": {"at": (0, 0, zb + BTN_Z + BTN_CAV + BTN_TOP + 0.5), "normal": (0, 0, 1),
                   "params": ["STROKE", "BTN_D", "BTN_CAV", "BTN_TOP"]},
        "Sieve": {"at": (SIEVE_D / 2 - 8, 0, zb + SIEVE_REST - 0.5), "normal": (0, 0, -1),
                  "params": ["SIEVE_D", "SIEVE_HOLE", "SIEVE_PITCH", "SKIRT_H"]},
        "Carrier rib": {"at": (0, 14, zb + (SIEVE_REST + CARRIER_TOP) / 2), "normal": (0, 1, 0),
                        "params": ["RIB_W", "RIB_D"]},
        "Rack": {"at": (ROD_SQ / 2 + 0.5, 0, zb + ROD_BOT + RACK_Z0 + RACK_L / 2), "normal": (1, 0, 0),
                 "params": ["RACK_PITCH", "RACK_DEPTH", "STROKE", "ROD_SQ", "ROD_PLAY"]},
        "Striker tongue": {"at": (ROD_SQ / 2 + ROD_PLAY + TONGUE_T + 0.3, 0, zb + TIP_Z + TONGUE_L / 2), "normal": (1, 0, 0),
                           "params": ["TONGUE_T", "TONGUE_L", "TONGUE_W", "TONGUE_BITE", "TONGUE_FLEX", "TONGUE_ROOT"]},
        "Spring": {"at": (SPRING_OD / 2 + 0.5, 0, zb + LID_TOP + STROKE / 2), "normal": (1, 0, 0),
                   "params": ["PRINT_SPRING", "PRELOAD", "TS_TURNS", "TS_COIL", "TS_SLOT"]},
    }
    if PULL_KNOB:
        del f["Button"], f["Spring"]
        f["Knob"] = {"at": (0, 0, zb + BTN_Z + NECK_H + KNOB_HEAD + 0.5), "normal": (0, 0, 1),
                     "params": ["PULL_KNOB", "STROKE", "KNOB_D", "NECK_H"]}
        f["Pin"] = {"at": (0, -(NECK_D / 2 + 0.5), zb + PIN_Z), "normal": (0, -1, 0), "params": ["PIN_D", "KNOB_SOCKET"]}
    return f


def labels():
    out = {"_views": {"front": "Front (key side)", "top": "Knob side" if PULL_KNOB else "Button side", "bottom": "Cup side"}}
    for name, f in features().items():
        out[name] = {"at": list(f["at"]), "normal": list(f["normal"])}
    return out


# Print orientation per part: "flip" turns it upside down. The cup prints as used, sieve down.
PRINT_FLIP = {"stencil": "", "body": "", "cup": "", "lid": "flip", "button": "flip", "spring": "", "knob": "flip"}


def for_print(p, turn):
    if turn == "flip":
        p = p.rotate(X, 180)
    low = p.bbox().min
    return p.translate(-low.x, -low.y, -low.z)


def shared(a, b):
    """Return the volume that two parts share, and 0 when they do not touch."""
    try:
        return float((a & b).volume or 0.0)
    except Exception:
        return 0.0


def slab_test(p, name):
    size = p.bbox().size
    # Each slab reaches 0.5 mm past the part, because a slab face on a part face makes the intersection fail.
    slab = Box(BED + 2, BED + 2, 1.5, align=Align.MIN).translate(-1, -1, 0)
    lo, hi = shared(p, slab.translate(0, 0, -0.5)), shared(p, slab.translate(0, 0, size.z - 1.0))
    # A part that is almost the same at both ends, like the spring, may differ a little; a wrong flip differs a lot.
    # The body is the exception: it prints as used, with its slim snap band down and the thick bayonet band of the lid up.
    assert name == "body" or lo >= 0.9 * hi, f"{name}: more material at the top than on the bed, check the flip"
    assert size.x <= BED and size.y <= BED, f"{name}: does not fit the bed"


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
        f.write(b"cocoa dispenser plate".ljust(80, b" "))
        f.write(struct.pack("<I", len(tris)))
        f.writelines(tris)


if __name__ == "__main__":
    import json
    import os
    import shutil
    import sys
    import time
    if "--serve" in sys.argv:
        from printforge_configurator import serve
        port = int(sys.argv[sys.argv.index("--port") + 1]) if "--port" in sys.argv else 8768
        host = "0.0.0.0" if "--lan" in sys.argv else "127.0.0.1"  # Use --lan to open the page from a phone.
        serve(__file__, port=port, open_browser="--open" in sys.argv, host=host)
        sys.exit()

    from smlibpy import export_step, export_stl, load

    if "--no-cache" in sys.argv:
        USE_CACHE = False
    t_run = time.monotonic()
    check_design()
    ps = parts()
    export_step(list(ps.values()), "cocoa_dispenser.step")
    pressed = parts(press=TRAVEL)  # Full press: the basket is on the ledge.
    export_step(list(pressed.values()), "cocoa_dispenser_pressed.step")
    taps = STROKE / RACK_PITCH
    print((f"one pull and push: about {taps:.0f} taps up and {taps:.0f} down" if PULL_KNOB else
           f"one press: about {taps:.0f} taps down and {taps:.0f} up") + f"; rack {RACK_L:.1f} mm, {RACK_TEETH} teeth")
    with open("labels.json", "w") as f:
        json.dump(labels(), f, indent=1)

    # The tongue must be on the rack at rest and at full press, and bite by TONGUE_BITE and no more.
    tongue = tongue_solid().translate(0, 0, BODY_Z)
    # The "loose" state moves the rod away from the tongue by the full play, as a printed guide can let it.
    for state, press, shift in (("rest", 0.0, 0.0), ("pressed", TRAVEL, 0.0), ("loose", 0.0, -ROD_PLAY)):
        tip_rod_z = TIP_Z - (ROD_BOT - press)  # Tip height in the rod frame.
        assert RACK_Z0 + 1 < tip_rod_z < RACK_Z0 + RACK_L - 1, f"{state}: the tongue tip is off the rack"
        # Against the plain square of the rod the nub must reach in by the bite, and no more.
        # Against the toothed rod it overlaps less, because it sits in a tooth valley.
        env = rect(ROD_SQ, ROD_SQ, ROD_TOP - ROD_BOT, shift, 0, BODY_Z + ROD_BOT - press)
        v_env, v_rod = shared(tongue, env), shared(tongue, rod(press).translate(shift, 0, 0))
        assert v_env > 0.05, f"{state}: the tongue does not reach the rod"
        assert v_env < TONGUE_BITE ** 2 * TONGUE_W * 2, f"{state}: the tongue is buried in the rod"
        assert v_rod < v_env + 0.01, f"{state}: the tongue is not over the teeth"
        print(f"tongue {state}: nub reaches {v_env:.2f} mm3 into the rod's square, {v_rod:.2f} mm3 into the teeth")
    # The tongue below its root gusset, swung out by its largest bend, must stay clear of the back of its pocket.
    free = tongue & rect(20, 20, TONGUE_L - ROOT_R - 0.2, 0, 0, BODY_Z + TIP_Z - 1.0)
    lid_bare = lid(with_tongue=False)
    for bend in (0.0, tongue_bend()[1]):
        v = shared(free.translate(bend, 0, 0), lid_bare)
        assert v < 0.01, f"the tongue swung out {bend:.2f} mm hits its pocket by {v:.2f} mm3"
    print(f"tongue swings {tongue_bend()[1]:.2f} mm at its end in a {TONGUE_FLEX:.2f} mm pocket; last crest {last_crest():.2f} mm above rest")
    # Interference in the use frame, at rest and at full press.
    # The check uses the lid without its tongue, because the design wants the bite of the tongue.
    for state, pp in (("rest", ps), ("pressed", pressed)):
        pp = dict(pp)
        pp["lid"] = lid(with_tongue=False)
        pp["cup"] = cup_plain(0.0 if state == "rest" else TRAVEL)
        names = list(pp)
        bbs = {k: v.bbox() for k, v in pp.items()}
        for i, a in enumerate(names):
            for b in names[i + 1:]:
                A, B = bbs[a], bbs[b]
                if any(A.max[k] < B.min[k] or B.max[k] < A.min[k] for k in range(3)):
                    continue  # The boxes are apart, so no boolean is necessary.
                v = shared(pp[a], pp[b])
                assert v < 0.5, f"{state}: {a} and {b} overlap by {v:.2f} mm3"

    # Each part on its own, then one plate STL from those meshes, so the sieve holes get one mesh.
    layout = {"body": (2, 2), "stencil": (76, 2), "lid": (166, 2), "cup": (2, 76), "button": (68, 76),
              "spring": (106, 76), "knob": (68, 76)}
    boxes = []
    if PRINT_SPRING and not PULL_KNOB:
        ps["spring"] = tube_spring()  # The spring prints at its free length.
    for name, p in ps.items():
        assert p.is_valid(), f"{name}: invalid solid"
        assert len(p.solids()) == 1, f"{name}: not one solid"
        pr = for_print(p, PRINT_FLIP[name])
        # The STL goes in the cache with the part: the 1,000 holes of the body take a long time to mesh.
        stl_key = KEYS.get("shell" if name == "body" else name)
        if name == "spring":
            stl_key = part_key("spring-free", SPRING_DEPS, tube_spring)
        cached_stl = CACHE_DIR / f"{name}-{stl_key}-{PRINT_FLIP[name] or 'up'}.stl" if (USE_CACHE and stl_key) else None
        if cached_stl and cached_stl.exists():
            shutil.copyfile(cached_stl, f"{name}.stl")
        else:
            slab_test(pr, name)
            # The 871 tiny sieve holes mesh fast with a coarse angle.
            export_stl(pr, f"{name}.stl", tolerance=0.05, angle=30.0 if name == "cup" else 12.0)
            if cached_stl:
                shutil.copyfile(f"{name}.stl", cached_stl)
        ps_ = pr.bbox().size
        x, y = layout[name]
        boxes.append((x, y, x + ps_.x, y + ps_.y))
        print(f"{name:8s} print {ps_.x:6.1f} x {ps_.y:6.1f} x {ps_.z:6.1f} mm, {p.volume / 1000:5.1f} cm3")
    for i, a in enumerate(boxes):
        assert a[2] <= BED and a[3] <= BED, "a part sticks off the bed"
        for b in boxes[i + 1:]:
            assert a[2] < b[0] or b[2] < a[0] or a[3] < b[1] or b[3] < a[1], "parts overlap on the plate"
    merge_stls([(f"{n}.stl", layout[n]) for n in ps], "cocoa_dispenser_plate.stl")
    # Every stencil shape, to print and swap: the plate carries the one STENCIL names.
    os.makedirs("stencils", exist_ok=True)
    for name in STENCILS:
        st = stencil(name)
        assert st.is_valid() and len(st.solids()) == 1, f"stencil {name}: an island has no bridge"
        export_stl(for_print(st, PRINT_FLIP["stencil"]), f"stencils/stencil_{name}.stl", tolerance=0.05, angle=12.0)
    pmax = (max(b[2] for b in boxes), max(b[3] for b in boxes))
    asm = list(parts().values())
    lo = [min(p.bbox().min[i] for p in asm) for i in range(3)]
    hi = [max(p.bbox().max[i] for p in asm) for i in range(3)]
    print(f"assembled {hi[0] - lo[0]:.1f} x {hi[1] - lo[1]:.1f} x {hi[2] - lo[2]:.1f} mm; plate {pmax[0]:.0f} x {pmax[1]:.0f} mm")
    if PULL_KNOB:
        print(f"knob {KNOB_D:.0f} mm on a {NECK_D:.0f} mm neck: {NECK_H:.0f} mm of finger room down, {NECK_H + STROKE:.0f} mm up; "
              f"pin {PIN_D:.1f} mm x {NECK_D:.0f} mm")
    else:
        print(f"spring {SPRING_REST:.1f} mm at rest, {SPRING_PRESSED:.1f} mm pressed (free {SPRING_L:.1f}, solid {SPRING_SOLID:.1f})")
    if PRINT_SPRING and not PULL_KNOB:
        # A coil spring estimate for the twisted coils, with PETG at about 2000 MPa. Printed parts vary, so test it.
        k = spring_rate()
        have, climb, flank = return_budget()
        print(f"spring rate about {k:.2f} N/mm: {k * PRELOAD:.1f} N at rest, {k * (PRELOAD + STROKE):.1f} N pressed, "
              f"coils twist {coil_strain() * 100:.1f}%, slot ceilings move {LAYER * math.pi * TS_OD / TS_PITCH:.2f} mm a layer")
        print(f"return: {have:.1f} N net of the basket load at the last tooth against {climb:.1f} N to climb its {flank:.0f} degree flank "
              f"({have / climb:.1f}x); press peak about {k * (PRELOAD + STROKE) + climb:.0f} N")
    print(f"wrote cocoa_dispenser.step, cocoa_dispenser_pressed.step, {len(ps)} part STLs, cocoa_dispenser_plate.stl, "
          f"{len(STENCILS)} stencils in stencils/, labels.json "
          f"in {time.monotonic() - t_run:.0f} s" + ("" if USE_CACHE else " without the cache"))
