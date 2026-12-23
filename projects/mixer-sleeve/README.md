# Mixer sleeve for the Behringer Xenyx 1002SFX

A wall sleeve that holds a Behringer Xenyx 1002SFX mixer upright. The sleeve
screws to an existing mount on the wall, and the mixer slides in from the open
top, front edge first, until it rests on the end stop. The knobs stay
reachable through the open front, and the rear jacks stay free at the top.

**[Try it in your browser](https://dz0ny.github.io/printforge/mixer-sleeve/)**: change the mixer size, the walls, the lips and the vents, and download the STL from the Parts tab. Nothing to install.

<p align="center">
  <img src="./views/sheet.png" alt="Labeled views of the mixer sleeve" width="900" />
</p>

**Printed and fitted on 2026-10-23**, at commit d45bee2: 190/188/189 mm
widths, 34 mm walls, 3.4 mm lips, 80 mm lip-free zone. The first print at
191 mm straight walls had side play and a wall broke off; this one is the
keeper. The current design adds the end lip, deeper side lips and a taller end
stop, and is not printed yet.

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
| `check_part.py` | The checker. With `LIP` 6.8 and `LIP_FILL_SLACK` 4.5 it flags about 1,460 mm² of overhang: about 1,000 mm² mostly under the side lips and 460 mm² under the curled end lip, which may sag printed flat |
| `device()`, `features()` in `mixer_sleeve.py` | The mixer body as a ghost for the configurator, and the named features with the settings behind each, used for the view tags and for click-to-highlight |
| `sections.png` | Cross-sections through the lip and the end stop |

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
| Left lip, Right lip | 6.8 mm lips over the mixer's side edges, with a fill underneath that is only 2.4 mm deep at a 34 mm wall. `LIP_BULGE` can make them reach further in the middle |
| Lip-free zone | The top 80 mm, where the lips stop so the raised jack section of the mixer stays clear of them |
| Open end | The top, where the mixer slides in |
| End stop | The stop at the bottom that carries the mixer. It wraps around the mixer's round front edge from wall to wall, and its outside curves the same way, so no ridge meets the hand. Its corners are almost square in plan, like the mixer's. It has no vents |
| Corner triangles | Only with `END_H` under 34 mm: at each wall the stop then runs down from the full height along a smooth S curve 20 mm wide |
| End lip | The curled top of the stop, from wall to wall, that keeps the mixer from sliding forward off the stop. It reaches 4 mm from the stop over the mixer's round front edge, with 0.5 mm clearance, and its tip is round |
| Back vents | 11.5 mm hexes in the back. The side walls are solid since the first print broke there |
| Floor fillet | The 6 mm rounding between the walls and the back plate |
| Gussets | Optional 10 mm ribs at 45° on the outside of each wall, off by default (`GUSSETS`) |

## Main settings

| Setting | Value | Meaning |
|---|---|---|
| `MIX_W × MIX_D × MIX_H` | 190 × 215 × 26 mm | Widest point, depth and thickness as the sleeve uses them |
| `MIX_W_BOTTOM`, `MIX_W_TOP`, `MIX_W_AT` | 188, 189, 110 mm | The body is barrel shaped: width at the bottom edge, at the sleeve's open end, and where the widest point sits. Measure these three |
| `FOOT_H`, `EDGE_R` | 4, 3 mm | The mixer's feet and bottom edge radius, on the ghost, so the checker knows the floor fillet clears the body |
| `CLEAR` | 0.5 mm | Gap on each side and at the end stop |
| `SLEEVE_H` | 213.5 mm | Total height, kept below a microphone arm hinge |
| `WALL_H` | 34 mm | Outer side wall height. The fill under the lips is as deep as the room above the mixer allows; up to `LIP_FILL_SLACK` less than `LIP` is accepted, beyond that `build()` says what to change |
| `WALL` | 3.6 mm | 8 lines: 4 wall loops per side, no infill |
| `END` | 2.7 mm | 6 lines: 3 wall loops per side, no infill |
| `FILLET` | 6 mm | Floor fillet between the walls and the back plate |
| `GUSSETS` | off | Ribs on the outside of each wall, 10 mm at 45°, 40 mm apart, for a stiffer wall joint |
| `BASE` | 3.08 mm | 11 layers at 0.28 mm |
| `LIP`, `LIP_T` | 6.8 mm, 1.96 mm | Lip reach and thickness. At a 34 mm wall there is 2.4 mm above the mixer for the fill, so the lips' underside is a 19° ramp |
| `LIP_BULGE` | 0 mm | Extra lip reach in the middle of the lips, off because it prints over air |
| `LIP_FILL_SLACK` | 4.5 mm | How much shallower than `LIP` the fill under the lips may be. 1.0 keeps a 45° fill, which at 6.8 mm lips needs `WALL_H` 38 |
| `LIP_FREE` | 80 mm | No lip on this length at the open end. The raised jack section needs about 74 mm |
| `END_H` | 34 mm | End stop height beside the end lip. Lower values dip between the walls and a shorter lip |
| `END_LIP_W`, `END_LIP` | 200 mm, 4 mm | Length and reach of the end lip. A length over the stop runs into both walls; 0 leaves the stop plain |
| `END_ROUND`, `TIP_ROUND` | 10.5 mm, 1.5 mm | Radius of the outside of the stop and wall ends, and of the lip tip |
| `MIX_FRONT_R`, `MIX_CORNER_R` | 6 mm, 3 mm | Radius of the mixer's front edge from the side, and of its front corners from above. Estimated from photos, about ±2 mm |
| `MIX_REAR_D`, `MIX_REAR_H` | 79 mm, 37 mm | Length and thickness of the raised jack section, estimated from photos. The fit check uses them |
| `END_CORNER_R` | 2 mm | Plan radius of the corners where the stop meets the walls. Rounder than the mixer's corners and the mixer cannot seat |
| `END_TRI` | 20 mm | Width of the S curves at the corners; 0 gives a 45° slope from the walls down to the stop |
| `LIP_STOP_GAP` | 20 mm | The lips stop this far before the end stop, clear of the corner rounding |
| `HOLE_PATTERN` | 80 × 80 mm | Mount screw spacing |
| `VENT_HEX`, `SIDE_HEX` | 11.5 mm, 9 mm | Back and side vent sizes. `SIDE_VENTS` is off |
| `NOZZLE`, `LINE`, `LAYER` | 0.4, 0.45, 0.28 mm | Printer settings the thicknesses are counted in |

Outside size: 198.2 × 34 × 213.5 mm.

## Print settings

`mixer_sleeve.3mf` already has these set on the object:

- Orientation: flat on the back plate, as the STL is exported. No supports are needed.
- 0.4 mm nozzle, 0.28 mm layers (0.2 mm first layer), 4 wall loops
- 15% gyroid sparse infill, 4 top and 3 bottom shell layers, aligned seam, auto brim

On a P1S the fitted version (d45bee2) slices to 122 layers, about 3 h 14 min and 153 g of PLA.
The floor edge at the open end stays sharp: smlibpy cannot round it where it runs into the floor fillets. The template uses PLA;
for a part that holds weight on a wall for years, switch the filament to PETG or ASA.

## In the browser

`web/index.html` is the configurator running in the browser on manifold-3d, published at
<https://dz0ny.github.io/printforge/mixer-sleeve/> on every push to main. The geometry is ported by hand in `mixer_sleeve.web.js`; the
settings and the derived sizes are translated from `mixer_sleeve.py` by the skill's
`web/export_web.py`. The browser version still has the design before the end lip. For that design the parts match smlibpy to 1.4 mm³ of 153 cm³, with every fillet and round the .py makes: the floor fillets bent along the walls, the end-stop fillet with its run round the floor fillets and up the corners, and the 1 mm rounds on the outer edges, the wall tops, the lip ends and the end stop. The .py stays the source of the STEP, the views and
the printed STL.
