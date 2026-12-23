"""Build the index site of every browser configurator: one page per model and a landing page.

Usage: `python3 site.py <projects dir> <out dir> [--repo URL]`.
For each <project>/<stem>.web.js it exports <out>/<project>/index.html with export_web.py, builds the
model once in Node (test_web.mjs fails on a broken part), and copies <project>/views/preview.png,
which `uv run preview.py <stem>.step` renders. When a port no longer matches its .py, the site gets the
committed <project>/web/ page instead, with a warning, so one stale port does not hold back the others. The landing page lists them from site.html, with
each model's first docstring line, its part and setting counts and its assembled size.
"""
import argparse
import ast
import html
import json
import shutil
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent


def summary(model):
    """Return the first line of the model's docstring, without the tool it is made with."""
    doc = ast.get_docstring(ast.parse(model.read_text(encoding="utf-8"))) or model.stem
    line = doc.strip().splitlines()[0].rstrip(".")
    return line.split(", made with")[0]


def build_page(model, dest, sizes):
    """Export and test one model. Raise CalledProcessError when the port does not build."""
    subprocess.run([sys.executable, str(HERE / "export_web.py"), str(model), "--out", str(dest / "index.html")], check=True)
    test_page(model, dest, sizes)


def test_page(model, dest, sizes):
    subprocess.run(["node", str(HERE / "test_web.mjs"), str(dest / f"{model.stem}.bundle.mjs"), "--json", str(sizes)], check=True)


def bundle_settings(bundle):
    """Return how many settings a built page shows, from its PF_SETTINGS line."""
    line = next(x for x in bundle.read_text(encoding="utf-8").splitlines() if x.startswith("const PF_SETTINGS = "))
    return sum(len(g["params"]) for g in json.loads(line.removeprefix("const PF_SETTINGS = ").rstrip(";")))


def mm(v):
    return f"{v:.0f}" if abs(v - round(v)) < 0.05 else f"{v:.1f}"


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("projects")
    ap.add_argument("out")
    ap.add_argument("--repo", default="https://github.com/dz0ny/printforge")
    a = ap.parse_args()
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    items = []
    for port in sorted(Path(a.projects).glob("*/*.web.js")):
        proj = port.parent
        model = port.with_name(port.name.replace(".web.js", ".py"))
        dest = out / proj.name
        sizes = dest / "sizes.json"
        try:
            build_page(model, dest, sizes)
        except subprocess.CalledProcessError:
            saved = proj / "web"
            if not (saved / "index.html").exists():
                raise
            print(f"::warning::{port.name} does not build with {model.name}; the site gets the committed "
                  f"{proj.name}/web/ page. Update the port.", flush=True)
            for name in ("index.html", f"{model.stem}.bundle.mjs"):
                shutil.copyfile(saved / name, dest / name)
            test_page(model, dest, sizes)
        info = json.loads(sizes.read_text())
        sizes.unlink()
        preview = proj / "views" / "preview.png"
        if preview.exists():
            shutil.copyfile(preview, dest / "preview.png")
        items.append({"slug": proj.name, "title": summary(model), "parts": len(info["parts"]),
                      "settings": bundle_settings(dest / f"{model.stem}.bundle.mjs"), "size": info["size"],
                      "preview": preview.exists()})

    # Rows of three; a last row of two or one spreads wider.
    spans = []
    n = len(items)
    for i in range(n):
        rest = n - (i - i % 3)
        spans.append("" if rest >= 3 else (" wide" if rest == 2 else " full"))
    cards = []
    for it, span in zip(items, spans):
        x, y, z = it["size"]
        size = f"{mm(x)} × {mm(y)} × {mm(z)} mm"
        parts = "1 part" if it["parts"] == 1 else f"{it['parts']} parts"
        img = (f'<figure class="stage"><img src="{it["slug"]}/preview.png" alt="{html.escape(it["title"])}, '
               f'rendered from the model" loading="lazy"></figure>' if it["preview"] else '<figure class="stage"></figure>')
        cards.append(
            f'    <a class="part{span}" href="{it["slug"]}/">\n'
            f'      {img}\n'
            f'      <div class="dim" aria-label="Assembled size {size}"><i></i><span>{size}</span><i></i></div>\n'
            f'      <h2>{html.escape(it["title"])}</h2>\n'
            f'      <p>{parts} to print, {it["settings"]} settings to change.</p>\n'
            f'      <span class="go">Customize</span>\n'
            f'    </a>')
    og = next((f"{it['slug']}/preview.png" for it in items if it["preview"]), "")
    page = (HERE / "site.html").read_text(encoding="utf-8")
    page = page.replace("/*PF_PARTS*/", "\n".join(cards)).replace("/*PF_REPO*/", a.repo).replace("/*PF_OG_IMAGE*/", og)
    (out / "index.html").write_text(page, encoding="utf-8")
    print(f"wrote {out / 'index.html'} with {n} parts")


if __name__ == "__main__":
    main()
