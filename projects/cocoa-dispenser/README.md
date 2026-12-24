# Cocoa dispenser with stencil and ratchet tapper

Push-pull cocoa duster for latte art, all parts printed and no spring. Hold it over the
coffee, pull the knob up and push it down again. The knob moves the cocoa cup, whose
floor is the sieve. Both ways a toothed rack clicks past a striker tongue in the lid:
every click shakes the cup, and the cocoa falls as a fine, even dust through the heart
in the stencil. No shutter: the fine holes hold the cocoa at rest, it bridges over
them, the way the LatteShot works.

**[Try it in your browser](https://dz0ny.github.io/printforge/cocoa-dispenser/)**: pick the stencil, change the sizes and fits,
cut the assembly in half, and download the STLs from the Parts tab. Nothing to install.

Version 4 has five parts and a pin of filament. One slim tube replaces the stand and the hopper, the stencil snaps into its bottom, and the rod is part of the
cocoa cup.

![exploded, in assembly order](views/exploded_iso.png)
![parts as they print](views/parts_row_iso.png)
![the cocoa cup](views/cup.png)
![section, rest and pressed](views/section_rest_pressed.png)
![stencil snapped into the body bottom, cut in half](views/snap_body.png)
![stencil with its two snap tabs](views/snap_stencil.png)
![the five stencils from above](views/stencils.png)
![tongue close-up](views/tongue_closeup.png)
![views](views/sheet.png)

The photos in `renders/` show version 3 and earlier. They are AI images made with Codex
from the CAD views. The CAD views are the truth.

## How it works

- The **cocoa cup** moves, sieve and all. Its floor has 0.8 mm holes on a 1.7 mm hex
  grid, 931 of them, and a 30 mm wall holds the cocoa. Cocoa bridges over 0.8 mm holes
  and stays put until something shakes it.
- Three **ribs** go from the cup wall up and in at 45° and meet on the axis, 29 mm above
  the floor. A square stem grows out of that joint and becomes the rod, with no block of
  plastic between them. A 12 mm **stop collar** on the stem lands under the lid hub at
  the top of the travel. Nothing touches the middle of the sieve. Version 3 had a round
  agitator foot on the rod there, which held the cocoa above it and packed it onto the
  middle holes.
- The **body** is one thin tube, 69 mm wide, with a 3 line (1.35 mm) wall between its two thicker bands. Its bore guides the cup
  with 0.3 mm play per side. It has no foot: you hold it just over the coffee. The
  twelve grip ribs start at the bottom rim, on the bed, and end under the thick bayonet
  band of the lid. The bottom band is only 2.25 mm thick.
- The **stencil** goes in from below and **snaps in**: push it straight up until it
  clicks, and pull the two ears down to take it off. Its collar is a low 3.2 mm ring that
  only guides it into the bore. Above each ear a 12 mm **snap tab** stands 9.3 mm tall,
  free between two slots. A 0.64 mm bead with 45° flanks on each tab, 8 mm above the
  flange, clicks into a groove round the body bore and bites 0.34 mm. The tab is long
  and has a fillet at its foot, so it strains about 0.8% going in. One 4 mm **key** on
  the ring fits a slot in the body rim, so the shape points one way only. Two flat ears,
  20 mm wide, reach 6 mm past the flange, for the fingers (`EAR_H` adds a raised lip to
  them). Between the stencil and the sieve is a 20 mm drop chamber.
- The **rod** is square. One face carries a **rack**: 9 triangular teeth, 3 mm pitch,
  1.3 mm deep, placed so the tongue is on the rack over the whole stroke.
- The **lid** locks into the top band with a **bayonet**: three
  lugs on its plug, a 35° turn and a click over a 0.3 mm bump. It sits 0.5 mm over the tube rim, and its top is flat: the knob lands on it. Its plate is as wide
  as the band, with 18 notches for the fingers.
- The lid also has a square guide hole, so the rack face always faces the tongue, the
  **striker tongue** in a pocket of the hub, and a 140° **pour opening** between the
  knob neck and the plug. The tongue is 12 mm long with a gusset at its root,
  and its nub has the slope of the teeth. Each tooth bends it 0.7 mm out and lets it snap
  back, and the click goes down the rod into the cup. The nub still reaches 0.4 mm into
  the teeth when the rod leans away by its full play. With the rod pushed to the tongue,
  its end swings 1.2 mm in a pocket with 1.6 mm of room.
- One pull and push of 21 mm is 7 taps up and 7 down. The knob lands on the lid at the
  bottom, and the stop collar meets the lid hub at the top. The stroke is a whole number
  of teeth, so the tongue rests unbent in a tooth valley at both stops. The knob rests
  down. Pull and push once for a light dust, two or three times for a full heart.
- **Dose**: `SIEVE_HOLE` sets the grain (0.8 cocoa, 0.6 to 0.7 cinnamon, which wants a
  0.2 mm nozzle or a test print), the number of strokes sets the amount, and the depth
  of cocoa sets the pressure on the sieve. Fill the cup 20 to 25 mm for a steady dose,
  below its rim, so no cocoa reaches the gap around the cup.
- The **knob** is a flat 40 mm disc, 3.2 mm thick, on a 13 mm neck, with 15 mm of finger
  room under the disc when it is down and 36 mm when it is up. The neck lands on the lid
  hub. The rod goes 8 mm into the neck, and a 13 mm
  piece of 1.75 mm filament through a 2 mm cross hole pins it, so a pull cannot slip the
  knob off.
- `PULL_KNOB = False` brings back the button on a spring: the printed slotted tube, or a
  bought metal spring with `PRINT_SPRING = False`. The slotted tube was dropped because
  its slot ceilings print 1.2 mm past the layer under them and can fuse, and its return
  force over the last tooth was marginal.

## Stencils

`STENCIL` picks the shape: 0 a heart, 1 the year 2027, 2 a bear, 3 a smiling face that
winks with its tongue out, 4 the euro sign. `SHAPE_W` is the heart's width, and every
other shape is scaled to reach as far from the centre as that heart, 28 mm at 50, which leaves 0.7 mm to the inside of the collar.
A shape with islands holds them with 1.6 mm bridges (`BRIDGE`), so each stencil
prints as one part: the 0 has one at its top and bottom, the bear's eyes hang on its
muzzle and the muzzle on its chin and two whiskers, and the face's eyes and grin hang
on rays out to its edge. The bridges leave thin pale lines in the cocoa, which the cloud
may partly fill (not tried yet). The build stops if a shape's finest line gets thinner
than two lines, so `SHAPE_W` goes from 36 to 50.

## Parts

| Part | Print orientation | Notes |
|---|---|---|
| Body | snap band down, as used, with an 8 mm brim inside and out: it is tall on a thin ring and came loose without one | tube, a slim band at the bottom with the snap groove and the key slot, a thick band at the top with three L grooves for the lid, twelve grip ribs from the bottom rim up; 69 mm wide, 109 mm tall |
| Stencil | flange down | heart or another shape cut out of a notched flange with two grip ears; the low guide ring, the two tall snap tabs and the key stand up; the beads have 45° flanks: no overhangs |
| Cup | floor down, as used | sieve, wall, three ribs, stem, stop collar and the rack rod in one part, 91 mm tall. The holes print vertical, the ribs lean 45°, a 45° cone under the stem and under the collar, and the down flanks of the teeth are 41° from vertical: no supports |
| Lid | upside down, flat top on the bed | plug with three bayonet lugs (1 mm overhangs), notched plate, square guide hole, pour opening; the tongue stands vertical in its pocket |
| Knob | upside down, disc on the bed | flat 40 mm disc, 13 mm neck, square socket and a cross hole for the pin |

No bought parts. Print the cup and the lid in PETG: the tongue flexes, and PLA creeps.
Food-safe PETG or PLA for the rest. The pin is a piece of filament. The model uses
0.16 mm layers.

## Assembly

1. The cup's rod through the lid's square hole from below, with the rack face toward the
   tongue (the side of the hub with the slot). It should click as it goes.
2. Push the knob onto the rod top and slide the filament pin through the cross hole.
3. Stencil into the body bottom: key into its slot, push straight up until both tabs click.
4. Lower the cup into the body, lugs of the lid into the top slots, push down and turn
   until it clicks.
5. Pour cocoa through the opening in the lid, 20 to 25 mm deep.
6. Hold the body just over the coffee, pull the knob up and push it down.
7. To change the stencil, pull it down by both ears. To clean the cup, twist the lid back and
   lift it: the cup comes out with it.

## Test first

Rebuilt, not printed. Print the lid and the cup first and click the rack past the
tongue by hand. Print the stencil and the bottom 15 mm of the body to try the snap: if it is loose or too hard to pull off, try `SNAP_BEAD` at 0.74 or 0.54. If the taps are weak, raise `TONGUE_BITE`
(the build then asks for more `TONGUE_FLEX`) or make the tongue three lines thick: with
no spring there is no return force to budget for. If the tongue breaks, lengthen `TONGUE_L`. Then shake the filled
cup over paper: nothing should fall at rest with 0.8 mm holes.

## Rebuilding fast

The model is smlibpy. Parts are cached on disk in `.cache/` as native `.smb` files,
keyed by the settings each part uses and the source of the whole script, and so are their
STLs. The cup's holes are cut once, in 2D before the extrusion. The interference
checks and the configurator drawing use a cup with no holes,
because meshing the holes for every check took minutes. A warm run takes about 30 s.
`--no-cache` builds everything from scratch; delete `.cache/` to start over.

## Files

- `cocoa_dispenser.py` the model; `uv run cocoa_dispenser.py` writes everything below.
  The `.py.bak` files are versions 1 and 2.
- `cocoa_dispenser.step` assembly with the knob up, `cocoa_dispenser_pressed.step` with it
  down, which is where it rests.
- `body.stl`, `stencil.stl`, `cup.stl`, `lid.stl`, `knob.stl`: five parts
  in print orientation, and `cocoa_dispenser_plate.stl` with all five on one plate.
- `stencils/` has a stencil for each shape: `stencil_heart.stl`, `stencil_2027.stl`,
  `stencil_bear.stl`, `stencil_smile.stl` and `stencil_euro.stl`. `STENCIL` picks the one
  on the plate and in the views.
- `sections.py` draws `views/section_rest_pressed.png` and `views/tongue_closeup.png`.
- `parts_view.py` draws `views/exploded_iso.png`, `views/parts_row_iso.png`, `views/cup.png` and the two snap-fit views.
- `uv run check_part.py cocoa_dispenser.py --max-overhang-area 600` checks
  each part and the assembly. Two findings stay by design: the heart's cusp counts as a
  knife edge, and the lid's thin wall is the tongue, two lines thick.
- `cocoa_dispenser.3mf` is the project saved from Bambu Studio. It still holds version 3.
- `cocoa_dispenser_v4.3mf` is this version for Bambu Studio: the body, lid, cup, knob and all five
  stencils as nine named objects on one P1S plate, in print orientation, with the settings of
  `print_settings.json`. Write it again after a build with
  `uv run make_3mf.py body.stl lid.stl cup.stl knob.stl stencils/*.stl --settings print_settings.json --template bambu_p1s_0.4.config --out cocoa_dispenser_v4.3mf`.
  Make a new project from `cocoa_dispenser_plate.stl` before printing version 4.
- `cocoa_body_test_15mm.3mf` is the bottom 15 mm of the body (8 g) to test the bed grip and the stencil snap, and
  `cocoa_body_brim.3mf` the whole body (47 g). Both are for PCTG on a textured plate, with the brim.
- `uv run cocoa_dispenser.py --serve` opens the configurator on port 8768. It shows
  the 35 settings a user should change: the stencil shape, sizes, fits, the taps, the
  tongue and the knob.
  The other values are fixed in the script. Its Section
  view cuts the assembly from the front, the side or the top, with a slider for the
  place of the cut and each part named on its cut face.
- `web/index.html` is the same configurator in the browser, built on manifold-3d from
  `cocoa_dispenser.web.js`, a hand port of the geometry; the settings and every derived
  size are translated from the .py by the skill's `web/export_web.py`. It is published
  at <https://dz0ny.github.io/printforge/cocoa-dispenser/>. The parts match smlibpy to 0.2 % in volume, the optional spring to 0.8 %.
  It runs the design rules of `check_design()`, but not the tongue and interference
  checks or the plate STL of a full `uv run cocoa_dispenser.py`.
