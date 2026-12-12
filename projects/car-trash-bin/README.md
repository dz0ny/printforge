# Car trash bin for a cup holder

A round bin that stands in a car cup holder. Trash goes in through a TPU disc
with swirl slits: the flaps bend in under a finger and spring back, so nothing
falls out on a bend. A ring screws onto the neck and clamps the disc. The base
screws onto the bottom and hides a coin pocket under the floor. The grip zone
above the cup holder takes one of four textures and your own lettering.

**[Try it in your browser](https://dz0ny.github.io/printforge/car-trash-bin/)**: change the cup holder size, texture and
lettering, and download the STLs from the Parts tab. Nothing to install.

<p align="center">
  <img src="./views/sheet.png" alt="Labeled views of the car trash bin" width="900" />
</p>

![section](views/section.png)
![the four textures with lettering: smooth, vertical ribs, horizontal rings, diamond studs](views/textures.png)

## Parts

| Part | Material | Prints |
|---|---|---|
| Body | PETG | Standing on its floor. 143 mm tall |
| Base (coin pocket) | PETG | Standing on its floor |
| Screw ring | PETG | Upside down, with the lip on the bed |
| Flap disc | TPU 95A | Flat, 5 layers |

PETG copes with a hot parked car better than PLA. ASA works too.

## How it works

- **Size.** The body is 73.2 mm wide at the top of the cup holder, 0.4 mm
  clear of a 74 mm holder on each side. It tapers to 70.2 mm at the base for a
  holder that narrows to 71 mm. Above the holder it is 75.2 mm across the
  texture. It stands 160 mm tall and holds about 0.48 l.
- **Threads.** Both threads have a 4 mm pitch and 1 mm teeth with 45° flanks,
  so they print standing without support. Each groove is the tooth grown by
  0.3 mm, cut along the same helix, so the parts are in phase by construction.
  The build checks that no two parts overlap when assembled, and that each
  part runs into the body when it is lifted half a pitch.
- **Flap lid.** The disc lies on a 4.5 mm land on the neck rim. The ring lip
  presses on the same land from above, so the disc is clamped on both faces
  and can't be pushed through. Six slits bow out from the centre. The ring
  stops on the disc with a 0.8 mm gap to the body, which leaves room to
  clamp it.
- **Coin pocket.** The base is a cup with a 64.6 mm bore and 12 mm of free
  height under the body floor. The body floor prints on the bed, so nothing
  has to bridge. The base rim nests under a 45° shoulder and stops on a
  1.4 mm ledge.
- **Textures.** `TEXTURE` picks one: 0 smooth, 1 vertical ribs, 2 horizontal
  rings with 45° flanks, 3 diamond studs on staggered rows, flat-topped with
  38° sides. The studs take about 15 s to build, the others a few seconds.
- **Lettering.** `TEXT` (up to 16 characters) is wrapped round the front of
  the tube, 0.8 mm proud of the texture, centred in the grip zone, with
  `TEXT_SIZE` as the capital height. Ribs stop above and below the letters, and
  studs leave a clear label patch. Rings run under the letters.

## Settings

The configurator shows 7 settings. Everything else is derived or fixed in the
script: thread play follows the nozzle (0.75 × nozzle per side, 0.3 mm), the
cup-holder play is 0.4 mm, the opening is the neck less a 4.5 mm clamping land
(58 mm in a 74 mm cup holder), the TPU disc is 5 layers, and the coin pocket is
12 mm, a stack of six 2 € coins.

| Group | Settings |
|---|---|
| 🚗 Cup holder | `HOLDER_D`, `HOLDER_BOT_D`, `HOLDER_DEPTH` |
| 🎨 Look | `TEXTURE` (dropdown), `TEXT`, `TEXT_SIZE` |
| 📏 Size | `BIN_H` |

The configurator's Parts tab shows the four parts in print orientation, each
with its size and an STL download.

## Files

| File | What it is |
|---|---|
| `car_trash_bin.py` | The parametric smlibpy model. Every size is a named setting at the top, in groups |
| `car_trash_bin_{body,base,ring,disc}.stl` | One print-ready mesh per part, in print orientation |
| `car_trash_bin_petg_plate.stl` | Body, base and ring on one plate |
| `car_trash_bin.step` | All four parts assembled, in the use orientation |
| `car_trash_bin_petg.3mf`, `car_trash_bin_tpu.3mf` | Bambu Studio projects with the recommended settings |
| `print_settings.json`, `print_settings_tpu.json` | The recommended slicer settings for each 3MF |
| `bambu_p1s_0.4.config` | Printer template: Bambu Lab P1S, 0.4 mm nozzle. Its filament is PLA, so pick PETG or TPU in the slicer |
| `labels.json` | Named anchor points that `render_views.py` draws as tags |
| `check_part.py` | The checker. Run it with `--max-overhang-area 320`, see "Checks" below |

## Rebuild

```bash
uv run car_trash_bin.py
uv run render_views.py car_trash_bin.step --labels labels.json --out views
uv run make_3mf.py car_trash_bin_petg_plate.stl --settings print_settings.json \
  --template bambu_p1s_0.4.config --out car_trash_bin_petg.3mf
uv run make_3mf.py car_trash_bin_disc.stl --settings print_settings_tpu.json \
  --template bambu_p1s_0.4.config --out car_trash_bin_tpu.3mf
```

To change it with sliders, with the cup holder shown as a ghost (in Claude Code
it is also the `car-trash-bin` server in `.claude/launch.json`, port 8769):

```bash
uv run car_trash_bin.py --serve --open
```

## In the browser, no Python

`web/index.html` is the same configurator running in the browser on
manifold-3d, published at <https://dz0ny.github.io/printforge/car-trash-bin/> by the Pages workflow on every push to main. It has the 7 settings, a 3D view with a cut-in-half mode, and a
Parts tab with an STL per part. It builds in under a second. Open it over http
with `python3 -m http.server --directory web` or the `car-trash-bin-web` server
in `.claude/launch.json`, or put the folder on any web host.

The geometry is ported by hand in `car_trash_bin.web.js`, while the settings and
every size come from `car_trash_bin.py`. Rebuild the page after changing
either:

```bash
python3 ../../skills/cad-print-design/web/export_web.py car_trash_bin.py
node ../../skills/cad-print-design/web/test_web.mjs web/car_trash_bin.bundle.mjs '{"TEXTURE": 3}'
```

Against smlibpy the bodies match to 0.2 % for every texture, the base and ring
to 1.1 % (the thread ends differ), and the threads mate. The page exports mesh
STLs only; the STEP and 3MFs still come from the Python model.

## Checks

```bash
uv run check_part.py car_trash_bin.py --max-overhang-area 320 --sculta
```

All parts are valid single solids. The walls are at least 1.35 mm, there are
no knife edges, and the coin pocket and the throat under the flaps stay
clear. The only overhang is the 1.4 mm ledge over the base rim, 303 mm² all
round. That is why the threshold is 320. A 1.4 mm ledge prints cleanly in
PETG.

With lettering, the undersides of the raised letters add 70 to 90 mm² of short
overhang, up to 1.8 mm deep. That prints without support, so check a lettered
build with `--max-overhang-area 450`. The checker found smooth, ribs and rings
with text clean at that threshold. Diamond studs with "BIN" flag one 1.8 mm
knife edge at a sharp corner of the font's B. It is harmless.

Sliced in Bambu Studio 2.x: the PETG plate takes 3 h 36 min and 123 g, and
the TPU disc 14 min and 4 g. Those figures are for the PLA template profile,
so PETG and TPU will run slower.

Rebuilt, not printed. The flap stiffness, the thread fit and the cup holder
fit need a test print.
