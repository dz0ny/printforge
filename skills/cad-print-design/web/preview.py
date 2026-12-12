# /// script
# dependencies = ["smlibpy==0.6.2", "pillow", "numpy"]
# ///
"""Render a clean preview of a model's STEP for the browser configurators' index page.

Usage: `uv run preview.py model.step [--out views/preview.png]`. One shaded iso view with its
edges, no title and no tags, cropped to the part on a transparent ground.
"""
import argparse
import io

import numpy as np
from PIL import Image
from smlibpy import import_step, render


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("step")
    ap.add_argument("--out", default="views/preview.png")
    ap.add_argument("--size", type=int, default=1200)
    a = ap.parse_args()
    shape = import_step(a.step)
    pieces = shape if isinstance(shape, (list, tuple)) else [shape]
    d = -np.array([1, -1, 0.8]) / np.linalg.norm([1, -1, 0.8])
    pic = render(pieces, view={"direction": tuple(d), "up": (0, 0, 1)}, size=(a.size, a.size), edges=True)
    img = np.asarray(Image.open(io.BytesIO(bytes(pic))).convert("RGB")).astype(int)
    # The ground is white: make it transparent, with a soft edge on the anti-aliased rim.
    dist = (255 * 3 - img.sum(axis=2)) / 3.0
    alpha = np.clip(dist * 12, 0, 255).astype(np.uint8)
    rgba = np.dstack([img.astype(np.uint8), alpha])
    ys, xs = np.nonzero(alpha > 8)
    pad = 12
    box = (max(xs.min() - pad, 0), max(ys.min() - pad, 0), min(xs.max() + pad, a.size), min(ys.max() + pad, a.size))
    Image.fromarray(rgba, "RGBA").crop(box).save(a.out, optimize=True)
    print(f"wrote {a.out}")


if __name__ == "__main__":
    main()
