# Flat tablet holder for a Lenovo Yoga Tablet 2 Pro (1380F)

A low tray that holds the tablet's own aluminium kickstand flat. The kickstand slides in from the
front under two side lips and two corner hoods, and a springy hook clicks up through its hole.
It has no mount yet.

The kickstand's sizes are measured, except the two corner radii, which are estimated from photos.
**Not printed yet.** Print the clamp test piece first.

![The holder with the kickstand in it](views/fit.png)

![Section through the clamp, front on the left](sections.png)

## How it works

- **In:** slide the kickstand back until it stops. Its edge pushes the hook down, and the hook pops up
  through the hole. Pull forward about 2.5 mm, and the hook reaches over the hole's rear edge.
- **Out:** push the kickstand back until it stops, press the hook down, and pull it forward.

## Kickstand sizes

| Setting | Value | What it is |
|---|---|---|
| `KS_T` | 1.35 mm, measured | Metal thickness at the free edge |
| `KS_W` | 215 mm, measured | Kickstand width, left to right |
| `KS_FLAT` | 40.3 mm, measured | From the free edge to where the curve starts |
| `KS_R` | 5 mm, estimate | Corner radius of the free edge |
| `HOLE_W`, `HOLE_L` | 32, 33.9 mm, measured | Hole width, and length toward the hinge |
| `HOLE_R` | 6 mm, estimate | Corner radius of the hole. The clamp uses `CLAMP_R`, 9 mm, so a hole up to about 9 mm fits |
| `HOLE_EDGE` | 8.15 mm, measured | Metal between the hole and the free edge |
| `HOLE_LEFT` | 92 mm, measured | Metal between the hole and the left side, seen from behind the tablet |

## Rebuild

```bash
uv run tablet_holder.py
uv run check_part.py tablet_holder.py --max-overhang-area 300
uv run render_views.py tablet_holder.step --labels labels.json --out views
for p in tablet_holder tablet_holder_clamp_test; do
  uv run make_3mf.py $p.stl --settings print_settings.json --template bambu_p1s_0.4.config --out $p.3mf
done
```

`uv run tablet_holder.py --serve --open` opens it with sliders. The overhang limit is raised because
the flagged faces are bridges held at both ends: 36 mm above the tongue's room, 1.65 mm at the hoods.

`tablet_holder_clamp_test.stl` is the middle of the holder alone, a short print to test the hook before
the whole part. It does not depend on the kickstand's width.

It prints standing on its front edge, in PETG, with a brim and no supports. Not printed yet.
