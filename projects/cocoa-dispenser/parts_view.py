# /// script
# dependencies = ["smlibpy==0.6.2", "pillow", "numpy"]
# ///
"""Parts views for the cocoa dispenser, with smlibpy's renderer and the labels of render_views.py.

views/exploded_iso.png stacks the parts on their common axis, in assembly order.
views/parts_row_iso.png lays them out in a row, each as it prints, and views/cup.png shows the cocoa cup alone.
views/snap_stencil.png and views/snap_body.png show the snap fit of the stencil.
"""
import sys
from pathlib import Path

here = Path(__file__).resolve().parent
sys.path.insert(0, str(here))
import cocoa_dispenser as m  # noqa: E402
from render_views import VIEWS, annotate, render_view  # noqa: E402

out = here / "views"
out.mkdir(exist_ok=True)
ORDER = ["stencil", "body", "cup", "lid", "spring", "button", "knob"]  # Bottom to top, as they go together.
NAMES = {"stencil": "Stencil", "body": "Body", "cup": "Cocoa cup", "lid": "Lid", "spring": "Spring", "button": "Button", "knob": "Knob"}
GAP = 18.0
_, _, ISO, UP = next(v for v in VIEWS if v[0] == "iso")


def label_at(p, name):
    """Return a label just outside a part on its +X side, which the iso camera sees at the right edge, at mid height."""
    bb = p.bbox()
    return {NAMES[name]: {"at": [bb.max.x + 0.5, (bb.min.y + bb.max.y) / 2, (bb.min.z + bb.max.z) / 2], "normal": [1, 0, 0]}}


def draw(pieces, path, title):
    labels = {}
    for name, p in pieces.items():
        labels.update(label_at(p, name))
    img, visible = render_view(list(pieces.values()), labels, ISO, UP)
    annotate(img, title, visible).save(path)
    print(f"{path}: {', '.join(v[0] for v in visible)}")


ps = m.parts()
ORDER = [n for n in ORDER if n in ps]
if "spring" in ps:
    ps["spring"] = m.tube_spring().translate(0, 0, m.BODY_Z + m.LID_TOP - m.SEAT_DEPTH)  # Free length, as it prints.

# Exploded: each part lifted clear of the one under it, on the common axis.
exploded, top = {}, None
for name in ORDER:
    p = ps[name]
    low = p.bbox().min.z
    if top is not None:
        p = p.translate(0, 0, top + GAP - low)
    exploded[name] = p
    top = p.bbox().max.z
draw(exploded, out / "exploded_iso.png", "Exploded, in assembly order")

# Parts row: each part as it prints, side by side on the bed.
row, x = {}, 0.0
for name in ORDER:
    p = m.for_print(ps[name], m.PRINT_FLIP[name])
    size = p.bbox().size
    row[name] = p.translate(x, -size.y / 2, 0)
    x += size.x + GAP
draw(row, out / "parts_row_iso.png", "Parts as they print")

# The cocoa cup on its own, as it prints.
img, _ = render_view([m.for_print(ps["cup"], m.PRINT_FLIP["cup"])], {}, ISO, UP)
img.save(out / "cup.png")
print(f"{out / 'cup.png'}")

# The snap fit: the stencil alone, and the bottom of the body with the stencil in it, cut in half.
img, _ = render_view([m.for_print(ps["stencil"], m.PRINT_FLIP["stencil"])], {}, ISO, UP)
img.save(out / "snap_stencil.png")
half = m.rect(200, 100, 30, 0, 50, -5)  # Keeps y > 0, so the cut face shows from -Y.
img, _ = render_view([ps["body"] & half, ps["stencil"] & half], {}, (0.35, -1, 0.5), UP)
img.save(out / "snap_body.png")
print(f"{out / 'snap_stencil.png'}, {out / 'snap_body.png'}")
