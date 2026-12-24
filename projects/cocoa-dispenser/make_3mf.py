# /// script
# dependencies = []
# ///
"""Write a Bambu Studio / OrcaSlicer 3MF project from one or more STLs and recommended settings.

Usage: `uv run make_3mf.py part.stl [more.stl ...] --settings print.json --out part.3mf [--template saved.3mf]`.
Each STL becomes its own object, named after its file, and the objects are laid out in rows on one plate.
The settings file holds slicer keys, for example {"layer_height": "0.28", "wall_loops": "3"}.
A value that is an object holds settings for the part of that name: {"body": {"brim_type": "outer_only"}}.
The script stores the settings on the object, and object settings override the project process.
With `--template`, the file also gets the printer, filament and process of a saved project.
The template is a saved .3mf or the `Metadata/project_settings.config` file from one.
"""
import argparse
import json
import struct
import uuid
from xml.sax.saxutils import quoteattr
import zipfile
from pathlib import Path

XML = '<?xml version="1.0" encoding="UTF-8"?>'
NS_3MF = "http://schemas.microsoft.com/3dmanufacturing/core/2015/02"
NS_BBL = "http://schemas.bambulab.com/package/2021"
NS_PKG = "http://schemas.openxmlformats.org/package/2006"
REL_MODEL = "http://schemas.microsoft.com/3dmanufacturing/2013/01/3dmodel"


def read_stl(path):
    """Return vertices and triangles from a binary or ASCII STL. Shared vertices merge."""
    data = Path(path).read_bytes()
    tris = []
    if data[:5] == b"solid" and b"facet" in data[:400]:
        pts = [tuple(float(v) for v in line.split()[1:4])
               for line in data.decode().splitlines() if line.strip().startswith("vertex")]
        tris = [pts[i:i + 3] for i in range(0, len(pts), 3)]
    else:
        n = struct.unpack("<I", data[80:84])[0]
        for i in range(n):
            o = 84 + i * 50 + 12
            v = struct.unpack("<9f", data[o:o + 36])
            tris.append([v[0:3], v[3:6], v[6:9]])
    index, verts, faces = {}, [], []
    for t in tris:
        f = []
        for p in t:
            key = tuple(round(c, 5) for c in p)
            if key not in index:
                index[key] = len(verts)
                verts.append(key)
            f.append(index[key])
        if len(set(f)) == 3:
            faces.append(f)
    return verts, faces


def place(sizes, bed, gap=4.0, keep_out=(20.0, 30.0)):
    """Return the centre of each part on the bed: rows from the front, in the order given.

    The first row starts to the right of keep_out, the corner where a P1S cannot print.
    """
    spots, x, y, row = [], keep_out[0], 2.0, 0.0
    for w, d in sizes:
        if x + w > bed[0] - 2.0 and row > 0:
            x, y, row = 2.0, y + row + gap, 0.0
        if y + d > bed[1] - 2.0:
            raise SystemExit("the parts do not fit one plate")
        spots.append((x + w / 2, y + d / 2))
        x, row = x + w + gap, max(row, d)
    return spots


def model_xml(parts, app):
    """Return the model file for parts, each (name, verts, faces, (x, y), height)."""
    lines = [XML, f'<model unit="millimeter" xml:lang="en-US" xmlns="{NS_3MF}" xmlns:BambuStudio="{NS_BBL}">',
             f' <metadata name="Application">{app}</metadata>',
             ' <metadata name="BambuStudio:3mfVersion">1</metadata>',
             ' <resources>']
    for i, (_, verts, faces, _, _) in enumerate(parts, 1):
        xs, ys, zs = zip(*verts)
        # Centre the mesh on its bounding box, as Bambu Studio does; the item lifts it by half its height.
        cx, cy, cz = ((min(c) + max(c)) / 2 for c in (xs, ys, zs))
        lines += [f'  <object id="{i}" type="model">', '   <mesh>', '    <vertices>']
        lines += [f'     <vertex x="{x - cx:.5f}" y="{y - cy:.5f}" z="{z - cz:.5f}"/>' for x, y, z in verts]
        lines += ['    </vertices>', '    <triangles>']
        lines += [f'     <triangle v1="{a}" v2="{b}" v3="{c}"/>' for a, b, c in faces]
        lines += ['    </triangles>', '   </mesh>', '  </object>']
    lines += [' </resources>', ' <build>']
    lines += [f'  <item objectid="{i}" transform="1 0 0 0 1 0 0 0 1 {x:.4f} {y:.4f} {h / 2:.4f}" printable="1"/>'
              for i, (_, _, _, (x, y), h) in enumerate(parts, 1)]
    lines += [' </build>', '</model>']
    return "\n".join(lines)


def brim_room(s):
    """Return the room a part needs around it for its outer brim, in mm."""
    return float(s.get("brim_width", 5)) if s.get("brim_type") in ("outer_only", "outer_and_inner") else 0.0


def settings_xml(parts, settings, own):
    lines = [XML, '<config>']
    for i, (name, _, faces, _, _) in enumerate(parts, 1):
        lines += [f'  <object id="{i}">',
                  f'    <metadata key="name" value={quoteattr(name)}/>',
                  '    <metadata key="extruder" value="1"/>']
        lines += [f'    <metadata key={quoteattr(k)} value={quoteattr(v)}/>' for k, v in {**settings, **own.get(name, {})}.items()]
        lines += [f'    <part id="{i}" subtype="normal_part" uuid="{uuid.uuid4()}">',
                  f'      <metadata key="name" value={quoteattr(name)}/>',
                  '      <metadata key="matrix" value="1 0 0 0 0 1 0 0 0 0 1 0 0 0 0 1"/>',
                  f'      <mesh_stat face_count="{len(faces)}" edges_fixed="0" degenerate_facets="0"'
                  ' facets_removed="0" facets_reversed="0" backwards_edges="0"/>',
                  '    </part>', '  </object>']
    lines += ['  <plate>',
              '    <metadata key="plater_id" value="1"/>',
              '    <metadata key="plater_name" value=""/>',
              '    <metadata key="locked" value="false"/>']
    for i in range(1, len(parts) + 1):
        lines += ['    <model_instance>', f'      <metadata key="object_id" value="{i}"/>',
                  '      <metadata key="instance_id" value="0"/>', '    </model_instance>']
    lines += ['  </plate>', '  <assemble>']
    lines += [f'   <assemble_item object_id="{i}" instance_id="0" transform="1 0 0 0 1 0 0 0 1'
              f' {x:.4f} {y:.4f} {h / 2:.4f}" offset="0 0 0" />' for i, (_, _, _, (x, y), h) in enumerate(parts, 1)]
    lines += ['  </assemble>', '</config>']
    return "\n".join(lines)


def package_files():
    types = "\n".join([XML, f'<Types xmlns="{NS_PKG}/content-types">',
                       f' <Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>',
                       ' <Default Extension="model" ContentType="application/vnd.ms-package.3dmanufacturing-3dmodel+xml"/>',
                       ' <Default Extension="png" ContentType="image/png"/>', '</Types>'])
    rels = "\n".join([XML, f'<Relationships xmlns="{NS_PKG}/relationships">',
                      f' <Relationship Target="/3D/3dmodel.model" Id="rel-1" Type="{REL_MODEL}"/>',
                      '</Relationships>'])
    return types, rels


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("stl", nargs="+", help="one or more STLs, each its own object")
    ap.add_argument("--settings", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--template", help="a Bambu Studio project (.3mf) or its project_settings.config")
    a = ap.parse_args()

    raw = {k: v for k, v in json.loads(Path(a.settings).read_text()).items() if not k.startswith("_")}
    settings = {k: str(v) for k, v in raw.items() if not isinstance(v, dict)}
    own = {part: {k: str(v) for k, v in d.items()} for part, d in raw.items() if isinstance(d, dict)}
    # Bambu Studio reads object settings from any 3MF, but only a template brings a printer preset.
    app, project, bed = "PrintForge", None, (256.0, 256.0)

    if a.template:
        if a.template.endswith(".3mf"):
            with zipfile.ZipFile(a.template) as z:
                project = json.loads(z.read("Metadata/project_settings.config"))
        else:
            project = json.loads(Path(a.template).read_text())
        app = "BambuStudio-" + project.get("version", "02.08.03.66")
        area = project.get("printable_area")
        if area:
            pts = [tuple(float(c) for c in p.split("x")) for p in area]
            bed = (max(p[0] for p in pts), max(p[1] for p in pts))
        changed = []
        for k, v in settings.items():
            if k in project:
                project[k] = [v] * len(project[k]) if isinstance(project[k], list) else v
                changed.append(k)
        diff = project.get("different_settings_to_system", ["", "", ""])
        diff[0] = ";".join(sorted(set(filter(None, diff[0].split(";"))) | set(changed)))
        project["different_settings_to_system"] = diff

    meshes = [(Path(f).stem, *read_stl(f)) for f in a.stl]
    boxes = [[(min(c), max(c)) for c in zip(*verts)] for _, verts, _ in meshes]
    if len(meshes) == 1:
        spots = [(bed[0] / 2, bed[1] / 2)]
    else:
        room = [2 * brim_room({**settings, **own.get(m[0], {})}) for m in meshes]
        spots = place([(b[0][1] - b[0][0] + r, b[1][1] - b[1][0] + r) for b, r in zip(boxes, room)], bed)
    parts = [(name, verts, faces, spot, b[2][1] - b[2][0]) for (name, verts, faces), spot, b in zip(meshes, spots, boxes)]
    types, rels = package_files()
    with zipfile.ZipFile(a.out, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("[Content_Types].xml", types)
        z.writestr("_rels/.rels", rels)
        z.writestr("3D/3dmodel.model", model_xml(parts, app))
        z.writestr("Metadata/model_settings.config", settings_xml(parts, settings, own))
        if project:
            z.writestr("Metadata/project_settings.config", json.dumps(project, indent=4))
    extra = ", printer and filament from the template" if project else ""
    print(f"wrote {a.out}: {len(parts)} object(s), {sum(len(p[2]) for p in parts)} triangles, {len(settings)} settings{extra}")
    for name, _, _, (x, y), h in parts:
        print(f"  {name:16s} at {x:6.1f}, {y:6.1f}, {h:5.1f} mm tall")


if __name__ == "__main__":
    main()
