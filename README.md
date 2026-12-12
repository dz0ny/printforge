<p align="center">
  <img src="./assets/printforge-icon.png" alt="PrintForge icon" width="120" />
</p>

<h1 align="center">PrintForge</h1>

<p align="center">
  Design 3D-printable parts by talking about them.
</p>

<p align="center">
  <img alt="Agent" src="https://img.shields.io/badge/agent-Claude%20Code-D97757" />
  <img alt="CAD" src="https://img.shields.io/badge/CAD-smlibpy-2F6DB5" />
  <img alt="Python" src="https://img.shields.io/badge/python-uv-DE5FE9" />
  <img alt="Output" src="https://img.shields.io/badge/output-STEP%20%7C%20STL-F2C200" />
</p>

<p align="center">
  <a href="https://dz0ny.github.io/printforge/"><b>Try the parts in your browser</b></a>: pick one, size it to your device, download the STL.
</p>

PrintForge is a Claude skill for designing holders, sleeves, mounts, brackets and
enclosures you can 3D print. Describe the part, or send a photo of the device it
has to hold. Claude writes a parametric smlibpy model, exports a STEP and a
print-ready STL, and renders labeled views of every side. Then you change it
the way you would with a friend at the workbench: *"make the lip 8 mm"*,
*"remove the lip from the top 6 cm"*, *"optimize for a 0.4 nozzle"*.

<p align="center">
  <img src="./assets/hero.jpg" alt="The mixer sleeve example, 3D printed and mounted on a wall" width="900" />
</p>

<p align="center"><sub>Illustration generated from the real model. The renders below come straight from the CAD file.</sub></p>

<p align="center">
  <img src="./assets/configurator.png" alt="The configurator: grouped sliders on the left, the sleeve with the mixer as a translucent ghost and its dimensions on the right" width="900" />
</p>

<p align="center"><sub>The live configurator. Change the device, the shell follows.</sub></p>

## Why PrintForge exists

Asking an AI for an STL usually ends in a mesh you can't change and a
conversation where "the left side" means something different to each of you.
PrintForge fixes both. Every number in the part is one named parameter in a
small Python script, every side and feature has a name that shows up in the
renders, and every change is rebuilt and checked before you see it. You stay in
charge of the design, and you can rebuild it yourself with one command.

## Highlights

- Plain-language changes to walls, lips, holes, vents, fillets and fits
- Named sides and features (*Left lip*, *Lip-free zone*, *Mount mark M1*) shown as tags in every view
- Labeled orthographic and isometric renders after every rebuild, so you inspect the part before you slice it
- Printer-aware sizes: walls and plates are whole numbers of extrusion lines and layers for your nozzle and layer height
- Print-ready STL in the print orientation, plus an editable STEP for Fusion, FreeCAD or Onshape
- A Bambu Studio / OrcaSlicer 3MF with the recommended layer height, walls and infill already set, checked by slicing it headless
- A live configurator: every setting a slider, grouped with icons, the device a translucent ghost inside the shell, rebuilt in seconds
- A technical drawing from the model: one view per page, dimensions traced from the geometry and shown on hover, zoomable, downloadable as SVG
- A checker that spots what a render hides: thin walls, knife edges, a part that runs into its device, a channel that got blocked, overhangs
- Design rules in the model itself, so a value that cannot work says what to change and to what
- Always `uv` and [smlibpy](https://smlibpy.classcad.ch), exact NURBS solids on the open-source SMLib kernel: no conda, no global installs, reproducible builds
- The smlibpy MCP server: Claude tries each step in a live session, checks it with drawings, sections and highlighted selections, and you can orbit the part in a live 3D view
- A growing list of smlibpy pitfalls the skill already knows how to avoid

## The configurator

Each project serves its own page, in the style of MakerWorld's Parametric
Model Maker but with the Python script as the source of truth:

- **Settings** come straight from the script. A heading comment with an emoji is a group, the trailing comment is the description, a `[min:max]` makes a slider. Derived values stay hidden and recompute.
- **The device** is a `device()` shape drawn as a ghost: the mixer on its feet, the gutter with its bead and hook, the downpipe. Click it and its sizes light up on the left.
- **Features** are named in `features()`: click the lip on the part and the lip settings highlight; click a setting and its feature is tagged on the part.
- **Dimensions** toggle the bounding box with its three sizes on the part.
- **Drawing**: Top, Front, Right and Iso, each on its own page, centred and as large as the page allows. Hover an edge to see its dimensions, click to pin them, Show all for the full chains. Download one page or all.

<p align="center">
  <img src="./assets/drawing.png" alt="The drawing view: the sleeve's top projection filling the page, hidden lines dashed, overall sizes" width="900" />
</p>

<p align="center">
  <img src="./assets/drawing_hover.png" alt="Hovering an edge shows its gaps to both neighbours and its distance from the datum" width="900" />
</p>

- **Rebuild** takes the model's own time, 0.3 s for the funnel, under 2 s for the sleeve, and repeats come from an in-memory cache. **Save to script** writes your values back into the Python file.
- **Design rules** run in the build: a wall too low for the lips does not crash, it says "raise WALL_H to at least 38.6 or lower LIP to 5.4".

The checker runs beside it:

```bash
uv run check_part.py mixer_sleeve.py
```

It casts rays through the walls, folds every edge, intersects the part with
its device and with every `keep_clear()` volume, and reads the overhangs off
the print STL. On the two examples it found a funnel blocked by its own
collar and a mixer that could not pass under its own lips.

## Examples

All the projects are smlibpy models, and each one also runs in the browser: see them all on the [landing page](https://dz0ny.github.io/printforge/). Each folder keeps its own copy of the
scripts, and each one's README says what changed in the port.

| Project | What it is | Device it fits | Live |
|---|---|---|---|
| [`projects/mixer-sleeve`](./projects/mixer-sleeve) | Wall sleeve with lips, hex vents and a low end stop | Behringer Xenyx 1002SFX mixer, 190 mm wide | **[Try it in your browser](https://dz0ny.github.io/printforge/mixer-sleeve/)** or `uv run mixer_sleeve.py --serve` |
| [`projects/gutter-outlet`](./projects/gutter-outlet) | Outlet funnel from a half-round gutter to a round downpipe, no inner lip anywhere | NW 280 gutter, 127 mm inside, to a 58 mm pipe | **[Try it in your browser](https://dz0ny.github.io/printforge/gutter-outlet/)** or `uv run gutter_outlet.py --serve` |
| [`projects/mixer-riser`](./projects/mixer-riser) | Two side pieces with a dovetail puzzle joint that hold the mixer sleeve above a keyboard, tilted 15° toward the player, no screws between prints | Yamaha Tyros 3, four M5 holes, outer pair 330 mm and inner pair 270 mm apart | **[Try it in your browser](https://dz0ny.github.io/printforge/mixer-riser/)** or `uv run mixer_riser.py --serve` |
| [`projects/cocoa-dispenser`](./projects/cocoa-dispenser) | Push-button cocoa duster for latte art: a sieve cup on a ratchet rack that taps as you press, a printed tube spring and five bayonet stencils | A coffee cup, held just above it | **[Try it in your browser](https://dz0ny.github.io/printforge/cocoa-dispenser/)** or `uv run cocoa_dispenser.py --serve` |
| [`projects/car-trash-bin`](./projects/car-trash-bin) | Cup-holder trash bin with a TPU swirl-slit flap lid, a screw ring and a hidden coin pocket; four grip textures and your own lettering | Car cup holder, 74 mm at the top, 60 mm deep | **[Try it in your browser](https://dz0ny.github.io/printforge/car-trash-bin/)** or `uv run car_trash_bin.py --serve` |

Each project is a folder with the model script, the STEP, the print-ready STL
and 3MF, labeled views and a README. Every one has a launcher in
`.claude/launch.json` that opens its configurator in the Claude browser pane.

<p align="center">
  <img src="./projects/gutter-outlet/views/sheet.png" alt="Labeled views of the gutter outlet funnel" width="900" />
</p>

## Showcase: mixer sleeve

[`projects/mixer-sleeve`](./projects/mixer-sleeve) was designed in one
conversation, starting from a photo of the label on a Behringer Xenyx 1002SFX
mixer. The sleeve screws to an existing wall mount, and the mixer drops in from
the top.

<p align="center">
  <img src="./assets/view_sheet.png" alt="Labeled views of the mixer sleeve: iso, left wall, right wall, mount face, knob side, open end, end stop" width="900" />
</p>

How it evolved, one plain-language request at a time:

| Request | What changed in the model |
|---|---|
| "Give me a sketch first" | Inline sketch with named sides before any CAD |
| "Rounded inner edges, smaller top flange" | 4 mm inside fillets, 3 mm lip |
| "The opening should be on the short side" | Slide axis swapped to the mixer's depth |
| "Sides should have openings for heat" | Hex vents on the back, side walls and end stop |
| "It's 2.5 cm thick" | Body thickness corrected from the spec sheet's 5 cm (knobs included) |
| "Remove the inserts, keep a small indicator" | Bosses replaced by 0.84 mm marks in solid pads |
| "4 mm narrower so it grips tightly" | Inside width 196 → 192 mm |
| "Lip 8 mm, filled at 45° so it prints" | 45° fill under each lip, prints flat without supports |
| "Make the end stop lower, the mixer is curved there" | End stop 16 mm with a 45° slope to the walls |
| "Optimize for a 0.4 nozzle, 0.28 layers" | Thicknesses tied to `LINE` and `LAYER` counts |
| "Faster print time?" | Thinner back plate, lower walls, 11.5 mm back vents |
| "Generate a 3MF with recommended parameters" | Print-ready 3MF, sliced headless to check: 110 layers, ~3 h, 127 g |
| "The wall is not high enough, needs to be 5 cm" | Walls 50 mm, a named `WALL_H` setting |
| "Narrow it, the mixer slides left and right" | Inside width 192 → 190 mm |
| "After printing the side broke off" | Side vents removed, 3.6 mm walls, 6 mm floor fillet, 45° gussets outside each wall |
| "Remove these legs" | Gussets behind a `GUSSETS` switch, off |
| "Make the viewer interactive" | Click a feature in the configurator and its settings light up on the left |
| "MakerWorld has this toggle that shows dimensions" | Dimensions toggle: bounding box with the three sizes on the part |
| "Can we have a technical drawing in the viewer?" | Drawing view: top, front, right and iso with hidden lines and sizes, downloadable as SVG |
| "Both sides 22 mm shorter, so lip-free" | Lip-free zone 60 → 80 mm |
| "Walls 4 mm lower" | Wall 36 mm, lip 4.4 mm so the fill under it stays at 45° |
| "The width is now too narrow" | Mixer width 190 mm measured, inside width 186 → 191 mm |
| "Lips should gently touch the edge" and "this would print in air, go back" | A lip with its tip lowest prints in air; reverted, lesson in the pitfalls |
| "The mixer is a bit oval, can we do something so the sleeve fits nicely" (with a photo) | Cavity, lips and fills follow a spline through three measured widths; the ghost too |
| "Perfect print" | The barrel-shaped sleeve printed and fits; noted in the project README |
| "Create a design that will angle another mixer at 15 degrees, with a photo and three laser readings" | The mixer riser: two side brackets and a lapped two-piece plate, since the holes span more than the bed |
| "Optimize for printing, we don't want screws joining two parts" | One piece per side, bracket and plate together, meeting in a dovetail puzzle joint; the checker caught a piece printed upside down |
| "See if we can have a script that spots these" | `check_part.py`: thin walls, knife edges, device overlap, keep-clear volumes, overhangs. It found a funnel outlet blocked by its own collar, and a mixer that could not pass under its own lips |

Every row was rebuilt, rendered and checked as a single solid before it was sent.

## How It Works

1. Describe the part, or attach a photo of the device it holds.
2. Claude asks for the real measurements, mount, nozzle, layer height and wall loops.
3. It tries the geometry step by step in the smlibpy MCP server, then writes a parametric smlibpy script and builds it with `uv`.
4. It renders labeled views, checks them, and sends you the views, STL and STEP.
5. It writes a 3MF with the recommended print settings for your printer, slices it to check, and tells you the time and grams.
6. You ask for changes by name. Claude edits one or two parameters and repeats.

## Install

**Claude Code**

```bash
git clone https://github.com/dz0ny/printforge.git
mkdir -p ~/.claude/skills
cp -R printforge/skills/cad-print-design ~/.claude/skills/
```

Install the smlibpy plugin. It adds the MCP server that builds, draws and
checks parts, and needs no account:

```bash
claude plugin marketplace add awv-informatik/smlibpy
claude plugin install smlibpy@smlibpy
```

Inside this repo the `.mcp.json` starts the same server.

Start a new Claude Code session and ask for a part. The skill loads by itself
when you mention an STL, a 3D print, or a holder for a device.

**Claude apps**

Download [`dist/cad-print-design.skill`](./dist/cad-print-design.skill) and
add it to your skills in Claude.

## Requirements

- [Claude Code](https://code.claude.com/docs) or a Claude app with skills enabled
- [uv](https://docs.astral.sh/uv/) on your path. It installs smlibpy from wheels on
  first use (Python 3.10 to 3.15, macOS, Linux, Windows). No conda, GPU or CAD system is needed.
- A slicer for the STL, for example Bambu Studio, OrcaSlicer or PrusaSlicer

## Rebuild the example yourself

```bash
cd printforge/projects/mixer-sleeve
uv run mixer_sleeve.py
uv run render_views.py mixer_sleeve.step --labels labels.json --out views
uv run make_3mf.py mixer_sleeve.stl --settings print_settings.json \
  --template bambu_p1s_0.4.config --out mixer_sleeve.3mf
```

Or skip the build and open [`mixer_sleeve.3mf`](./projects/mixer-sleeve/mixer_sleeve.3mf) in Bambu Studio:
it is set up for a P1S with a 0.4 mm nozzle, 0.28 mm layers and 4 wall loops,
and slices to about 3 h 14 min and 153 g of PLA.

Change any number at the top of `mixer_sleeve.py` and run the two commands
again. See the [project README](./projects/mixer-sleeve/README.md) for the
named features and parameters.

Or adjust it live. The configurator exposes every setting at the top of the
script as a slider, shows the mixer as a translucent ghost inside the sleeve,
and rebuilds the part on demand:

```bash
cd printforge/projects/mixer-sleeve
uv run mixer_sleeve.py --serve --open
```

"Save to script" writes your values back into `mixer_sleeve.py`. In Claude
Code the same server is the `mixer-sleeve` entry in `.claude/launch.json`.

<p align="center">
  <img src="./assets/configurator_feature.png" alt="Clicking the lip on the part highlights the lip settings in the panel" width="900" />
</p>

<p align="center"><sub>Click a feature on the part and its settings light up. Click a setting and the feature is tagged on the part.</sub></p>

The configurator is its own package, `printforge-configurator`, with no
dependencies of its own. Any smlibpy project can use it:

```bash
uv add "printforge-configurator @ git+https://github.com/dz0ny/printforge#subdirectory=skills/cad-print-design/configurator"
```

Or run it on any script without installing anything:

```bash
uvx --from "git+https://github.com/dz0ny/printforge#subdirectory=skills/cad-print-design/configurator" printforge-configurator model.py --open
```

## Repository layout

| Path | What it is |
|---|---|
| `skills/cad-print-design/` | The skill: instructions, smlibpy pitfalls, view renderer, part checker, example |
| `.mcp.json` | Starts the smlibpy MCP server for sessions in this repo |
| `skills/cad-print-design/configurator/` | The `printforge-configurator` package: the live configurator server and page |
| `.claude/launch.json` | Launchers that open each project's configurator in the Claude browser pane |
| `projects/` | Parts designed with the skill, each one rebuildable with `uv run` |
| `dist/` | The packaged `.skill` file for Claude apps |
| `assets/` | README images |
