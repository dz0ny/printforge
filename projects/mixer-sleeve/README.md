# Mixer sleeve for the Behringer Xenyx 1002SFX

A wall sleeve that holds a Behringer Xenyx 1002SFX mixer upright. The sleeve
screws to an existing mount on the wall, and the mixer slides in from the open
top, front edge first, until it rests on the end stop. The knobs stay
reachable through the open front, and the rear jacks stay free at the top.

**[Try it in your browser](https://dz0ny.github.io/printforge/mixer-sleeve/)**: change the mixer size, the walls, the lips, the vents and the top clip, and download the STLs from the Parts tab. Nothing to install.

<p align="center">
  <img src="./views/sheet.png" alt="Labeled views of the mixer sleeve" width="900" />
</p>

**Printed and fitted on 2026-12-25**: the current design, with the low end lip,
the deeper side lips and the taller end stop, fits the mixer perfectly. The end
lip follows the front of the mixer from a phone scan of the same day. An earlier
version, commit d45bee2, was fitted on 2026-10-23. The first print, at 191 mm with
straight walls, had side play and a wall broke off.

## Files

| File | What it is |
|---|---|
| `mixer_sleeve.py` | The parametric smlibpy model. Every size is a named setting at the top |
| `mixer_sleeve.stl` | Print-ready mesh, already lying flat on its back |
| `mixer_sleeve.step` | Editable CAD file, standing upright as mounted |
| `mixer_sleeve.3mf` | Bambu Studio project with the recommended print settings, ready to slice |
| `print_settings.json` | The recommended slicer settings that go into the 3MF |
| `bambu_p1s_0.4.config` | Printer and filament template: Bambu Lab P1S, 0.4 mm nozzle, Bambu PLA Basic |
| `make_3mf.py` | Builds the 3MF from the STL, the settings and the template |
| `labels.json` | Named anchor points that `render_views.py` draws as tags |
| `render_views.py` | Renders the labeled views in `views/` |
| `check_part.py` | The checker. All checks pass |
| `device()`, `features()` in `mixer_sleeve.py` | The mixer body as a ghost for the configurator, and the named features with the settings behind each, used for the view tags and for click-to-highlight |
| `sections.png` | Cross-sections through the lip and the end stop |
| `top_clip.py`, `.stl`, `.step`, `.3mf` | The removable top clip, a separate small print |

## Rebuild

```bash
uv run mixer_sleeve.py
uv run render_views.py mixer_sleeve.step --labels labels.json --out views
uv run make_3mf.py mixer_sleeve.stl --settings print_settings.json \
  --template bambu_p1s_0.4.config --out mixer_sleeve.3mf
```

For another printer, save any project in Bambu Studio or OrcaSlicer with your
printer and filament, and pass that `.3mf` as `--template`.

To adjust the sleeve with sliders instead, serve the configurator from the
script itself. It opens at <http://127.0.0.1:8765/>:

```bash
uv run mixer_sleeve.py --serve --open
```

<p align="center">
  <img src="../../assets/configurator_feature.png" alt="The configurator with the Left lip feature selected" width="900" />
</p>

## Named sides and features

Use these names when you ask for a change.

| Name | Where it is |
|---|---|
| Back plate / Mount face | The flat back that screws to the wall mount |
| Mount marks M1–M4 | Small marks for the mount screws, 80 × 80 mm apart, each in a solid pad |
| Left wall, Right wall | The long sides that grip the mixer. Their inner faces bow to follow the body, from a spline through the three measured widths |
| Left lip, Right lip | 6.8 mm lips over the mixer's side edges. Their underside is one 45° bevel from the wall to the tip, so they print without a flat overhang and do not snap at the wall. `LIP_BULGE` can make them reach further in the middle |
| Lip-free zone | The top 80 mm, where the lips stop so the raised jack section of the mixer stays clear of them |
| Open end | The top, where the mixer slides in |
| End stop | The stop at the bottom that carries the mixer. It wraps around the mixer's round front edge from wall to wall, and its outside curves the same way, so no ridge meets the hand. Its corners are almost square in plan, like the mixer's. It has no vents |
| Corner triangles | Only with `END_H` under `END_TOP`: at each wall the stop then runs down along a smooth S curve 20 mm wide |
| End lip | The top of the stop, from wall to wall, that keeps the mixer from coming forward off the stop. The mixer's front leans back 4.4 mm up to its panel, and the lip follows it for 2.5 mm. It ends about 2 mm below the panel, so the hand does not drag over it, and prints without supports. Its tip is round |
| Back vents | 11.5 mm hexes in the back. The side walls are solid since the first print broke there |
| Floor fillet | The 6 mm rounding between the walls and the back plate |
| Gussets | Optional 10 mm ribs at 45° on the outside of each wall, off by default (`GUSSETS`) |

## Main settings

| Setting | Value | Meaning |
|---|---|---|
| `MIX_W × MIX_D × MIX_H` | 190 × 220.7 × 26 mm | Widest point, depth and thickness as the sleeve uses them |
| `MIX_W_BOTTOM`, `MIX_W_TOP`, `MIX_W_AT` | 188, 189, 110 mm | The body is barrel shaped: width at the bottom edge, at the sleeve's open end, and where the widest point sits. Measure these three |
| `FOOT_H`, `EDGE_R` | 4, 3 mm | The mixer's feet and bottom edge radius, on the ghost, so the checker knows the floor fillet clears the body |
| `CLEAR` | 0.5 mm | Gap on each side and at the end stop |
| `SLEEVE_H` | 213.5 mm | Total height, kept below a microphone arm hinge |
| `WALL_H` | 38.4 mm | Outer side wall height, which leaves room for the full bevel under the lips. If it is too low, `build()` says what to change |
| `WALL` | 3.6 mm | 8 lines: 4 wall loops per side, no infill |
| `END` | 2.7 mm | 6 lines: 3 wall loops per side, no infill |
| `FILLET` | 6 mm | Floor fillet between the walls and the back plate |
| `GUSSETS` | off | Ribs on the outside of each wall, 10 mm at 45°, 40 mm apart, for a stiffer wall joint |
| `BASE` | 3.08 mm | 11 layers at 0.28 mm |
| `LIP`, `LIP_T` | 6.8 mm, 1.96 mm | Lip reach, and thickness at the tip. At the wall the lip is 8.8 mm thick |
| `LIP_BULGE` | 0 mm | Extra lip reach in the middle of the lips, off because it prints over air |
| `LIP_FILL_SLACK` | 0.1 mm | How much shallower than `LIP` the bevel may be. More leaves a flat part at the wall, which sags and snaps |
| `LIP_FREE` | 80 mm | No lip on this length at the open end. The raised jack section needs about 74 mm |
| `END_TOP`, `END_H` | 27 mm, 27 mm | Height of the end lip, to which the side walls slope down, and of the stop beside it. A lower `END_H` dips between the walls and a shorter lip |
| `END_LIP_W`, `END_LIP` | 200 mm, 2.5 mm | Length and reach of the end lip, from the stop. A length over the stop runs into both walls; 0 leaves the stop plain |
| `END_LIP_GAP` | 1.2 mm | Play over the mixer under the end lip. It covers the error of the scan, about 1 mm |
| `END_ROUND`, `TIP_ROUND` | 4 mm, 1.2 mm | Radius of the outside of the stop and wall ends, and of the lip tip |
| `MIX_NOSE_H`, `MIX_LEAN` | 14.5 mm, 4.4 mm | Height where the mixer's front starts to lean back, and how far it leans up to the panel. From the scan |
| `MIX_KNOB_D` | 18 mm | Distance from the front to the first knobs, from the scan |
| `MIX_CORNER_R` | 3 mm | Radius of the mixer's front corners from above. Estimated from photos, about ±2 mm |
| `MIX_REAR_D`, `MIX_REAR_H` | 84.7 mm, 37 mm | Length and thickness of the raised jack section, the length from the scan. The fit check uses them |
| `END_CORNER_R` | 2 mm | Plan radius of the corners where the stop meets the walls. Rounder than the mixer's corners and the mixer cannot seat |
| `END_TRI` | 20 mm | Width of the S curves at the corners; 0 gives a 45° slope from the walls down to the stop |
| `LIP_STOP_GAP` | 20 mm | The lips stop this far before the end stop, clear of the corner rounding |
| `HOLE_PATTERN` | 80 × 80 mm | Mount screw spacing |
| `VENT_HEX`, `SIDE_HEX` | 11.5 mm, 9 mm | Back and side vent sizes. `SIDE_VENTS` is off |
| `NOZZLE`, `LINE`, `LAYER` | 0.4, 0.45, 0.28 mm | Printer settings the thicknesses are counted in |

Outside size: 198.2 × 38.4 × 213.5 mm.

## Top clip

A separate, removable clip that keeps the top of the mixer from coming forward, like the end lip does at the bottom.
It is not printed yet.

<p align="center">
  <img src="./views/top_clip.png" alt="The top clip alone, in the sleeve, cut through a stud, and from the other side" width="900" />
</p>

Slide the mixer in first. Then push the clip down over the top edge of the back plate: the short tongue goes between
the plate and the mixer, and the springy tongue goes behind the plate, where its seven studs snap into the second and third
rows of vents. Pull the clip up to take it off.

- It is 51 mm wide, four vents, centred on the MIC 2 jack and left of the USB socket.
- `CLIP_ROWS` 2 gives the springy tongue its second row of studs; 1 makes it shorter.
- It needs 3.7 mm free behind the back plate, down to 43 mm from the top edge.
- Its settings are the `CLIP_` values in `mixer_sleeve.py`.
- The first print was too short: its lip landed on the rear face of the mixer. In the photo the rear stood about 1.8 mm further out than
  the scan says, and the mixer lifts a little in the sleeve. The arm now has 3 mm of play at the rear (`CLIP_PLAY_X`) and the lip sits 4 mm over
  the jack panel (`CLIP_PLAY_Z`). That second print hooks over the mixer. The current
  clip is wider, with a longer tongue, and is not printed yet.
- The arm is 4 mm thick at the lip (`CLIP_ARM`) and 6.5 mm at the back plate (`CLIP_ARM_ROOT`), where the load is highest.
- `CLIP_MARK` cuts a row of hexes into the back of the arm for looks; 0 leaves it plain.
- `CLIP_STUD_H` sets how hard it snaps, `CLIP_LIP` how far it reaches over the jack panel, and `CLIP_HEX_FIRST` which vents it uses.
- `top_clip_v3.3mf` is the current clip; `top_clip_v2.3mf` is the narrower one before it, and `top_clip.3mf` the first, too short one. It lies on its side, so the layers run along the arm. No supports, about 35 min and 24 g.

```bash
uv run top_clip.py --views
uv run make_3mf.py top_clip.stl --settings print_settings.json \
  --template bambu_p1s_0.4.config --out top_clip_v3.3mf
```

## Print settings

`mixer_sleeve.3mf` already has these set on the object:

- Orientation: flat on the back plate, as the STL is exported. No supports are needed.
- 0.4 mm nozzle, 0.28 mm layers (0.2 mm first layer), 4 wall loops
- 15% gyroid sparse infill, 4 top and 3 bottom shell layers, aligned seam, auto brim

On a P1S the current version slices to about 3 h 27 min and 168 g of PLA.
The floor edge at the open end stays sharp: smlibpy cannot round it where it runs into the floor fillets. The template uses PLA;
for a part that holds weight on a wall for years, switch the filament to PETG or ASA.

## In the browser

`web/index.html` is the configurator running in the browser on manifold-3d, published at
<https://dz0ny.github.io/printforge/mixer-sleeve/> on every push to main. The geometry is ported by hand in `mixer_sleeve.web.js`; the
settings and the derived sizes are translated from `mixer_sleeve.py` by the skill's
`web/export_web.py`. The part matches smlibpy closely: 168.92 against 168.99 cm³, with small thin skins
on either side where the two round off curves differently. It has the curved stop and end lip, the 45° bevel under
the side lips, the slope of the walls and the 1 mm rounds. The top clip is there as a second part, and matches `top_clip.py` within 18 mm³; `CLIP_HEXES` 0 leaves it out.
The local configurator (`--serve`) shows only the sleeve, so the clip settings change nothing there. The .py stays the source of the STEP, the views and
the printed STL.
