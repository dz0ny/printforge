# /// script
# dependencies = []
# ///
"""Export a printforge model as one HTML page that builds it in the browser with manifold-3d. No Python at run time.

Usage: `uv run export_web.py model.py [--js model.web.js] [--out web/index.html]`.

The model's geometry is ported by hand to `<stem>.web.js`, a function `pfModel(P, pf)`
that returns `{parts: {name: Manifold}, device, printFlip}` (see pf_kit.js for the
helpers, which mirror smlibpy's). Everything else is translated from the .py:

- the settings the configurator shows, with their groups, ranges, dropdowns and text
  boxes, read by the same parser as the Python configurator;
- every UPPER_CASE value set before the first `def`, the fixed values and the derived
  ones, translated from Python to a JS function `pfParams(overrides)`. Arithmetic,
  min/max/abs/round/int, math.*, tuples and indexing translate; anything else stops
  the export with the line it cannot read.

So a new fit, wall or derived size in the .py reaches the page on the next export,
and only geometry needs porting. The page also gets `<stem>.bundle.mjs`, the same
code as an ES module, which `test_web.mjs` builds in Node to compare with smlibpy.
"""
import argparse
import ast
import base64
import json
import os
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "configurator"))
from printforge_configurator.server import parse_model  # noqa: E402

FONT = "Lato-Regular.ttf"  # smlibpy's default Text font, so the lettering matches.
MANIFOLD = "3.5.5"         # Pinned to match the manifold.js the page imports from jsdelivr.
WEB_DIR = Path(os.environ.get("PF_WEB_DIR", Path.home() / ".cache" / "printforge" / "web"))
INSTALL = f"npm install --prefix {WEB_DIR} manifold-3d@{MANIFOLD} opentype.js@1.3.4"

OPS = {ast.Add: "+", ast.Sub: "-", ast.Mult: "*", ast.Div: "/", ast.Pow: "**"}
CMP = {ast.Lt: "<", ast.LtE: "<=", ast.Gt: ">", ast.GtE: ">=", ast.Eq: "===", ast.NotEq: "!=="}
MATH = {"sqrt", "sin", "cos", "tan", "atan", "atan2", "asin", "acos", "floor", "ceil", "hypot", "log", "exp"}


class Untranslatable(Exception):
    pass


LOCALS = set()  # Loop names of the comprehension being translated.


def js(node, names):
    """Translate one Python expression to JS; names are the constants defined so far."""
    t = type(node)
    if t is ast.Constant:
        if isinstance(node.value, bool):
            return "true" if node.value else "false"
        if isinstance(node.value, (int, float, str)):
            return json.dumps(node.value)
    elif t is ast.Name:
        if node.id in LOCALS:
            return node.id
        if node.id in names:
            return f"P.{node.id}"
        if node.id in ("True", "False"):
            return node.id.lower()
    elif t is ast.UnaryOp and isinstance(node.op, (ast.USub, ast.UAdd)):
        return f"({'-' if isinstance(node.op, ast.USub) else '+'}{js(node.operand, names)})"
    elif t is ast.BinOp:
        a, b = js(node.left, names), js(node.right, names)
        if type(node.op) in OPS:
            return f"({a} {OPS[type(node.op)]} {b})"
        if isinstance(node.op, ast.FloorDiv):
            return f"Math.floor({a} / {b})"
        if isinstance(node.op, ast.Mod):  # Python's % takes the sign of the divisor.
            return f"((({a} % {b}) + {b}) % {b})"
    elif t is ast.Compare and len(node.ops) == 1 and type(node.ops[0]) in CMP:
        return f"({js(node.left, names)} {CMP[type(node.ops[0])]} {js(node.comparators[0], names)})"
    elif t is ast.IfExp:
        return f"({js(node.test, names)} ? {js(node.body, names)} : {js(node.orelse, names)})"
    elif t in (ast.Tuple, ast.List):
        return "[" + ", ".join(js(e, names) for e in node.elts) + "]"
    elif t is ast.ListComp and len(node.generators) == 1:
        g = node.generators[0]
        it = g.iter
        if (isinstance(g.target, ast.Name) and not g.ifs and isinstance(it, ast.Call)
                and isinstance(it.func, ast.Name) and it.func.id == "range" and len(it.args) == 1):
            n = js(it.args[0], names)
            LOCALS.add(g.target.id)
            try:
                body = js(node.elt, names)
            finally:
                LOCALS.discard(g.target.id)
            return f"Array.from({{ length: {n} }}, (_, {g.target.id}) => {body})"
    elif t is ast.Subscript:
        return f"{js(node.value, names)}[{js(node.slice, names)}]"
    elif t is ast.Attribute and isinstance(node.value, ast.Name) and node.value.id == "math":
        if node.attr == "pi":
            return "Math.PI"
    elif t is ast.Call and not node.keywords:
        args = [js(a, names) for a in node.args]
        f = node.func
        if isinstance(f, ast.Name):
            if f.id in ("min", "max", "abs"):
                return f"Math.{f.id}({', '.join(args)})"
            if f.id == "int":
                return f"Math.trunc({args[0]})"
            if f.id == "float":
                return f"Number({args[0]})"
            if f.id == "round":
                if len(args) == 1:
                    return f"Math.round({args[0]})"
                return f"(Math.round({args[0]} * 10 ** {args[1]}) / 10 ** {args[1]})"
        if isinstance(f, ast.Attribute) and isinstance(f.value, ast.Name) and f.value.id == "math":
            if f.attr in MATH:
                return f"Math.{f.attr}({', '.join(args)})"
            if f.attr == "radians":
                return f"({args[0]} * Math.PI / 180)"
            if f.attr == "degrees":
                return f"({args[0]} * 180 / Math.PI)"
    raise Untranslatable(ast.unparse(node))


def assign_js(node, names, out, bad, indent):
    """Translate one constants-block statement: NAME = expr, A, B = x, y, or an if/else of them."""
    pad = "  " * indent
    if isinstance(node, ast.If):
        try:
            test = js(node.test, names)
        except Untranslatable as e:
            bad.append(f"line {node.lineno}: if {e}")
            return
        out.append(f"{pad}if ({test}) {{")
        for n in node.body:
            assign_js(n, names, out, bad, indent + 1)
        if node.orelse:
            out.append(f"{pad}}} else {{")
            for n in node.orelse:
                assign_js(n, names, out, bad, indent + 1)
        out.append(f"{pad}}}")
        return
    if not isinstance(node, (ast.Assign, ast.AnnAssign)) or node.value is None:
        return
    targets = node.targets if isinstance(node, ast.Assign) else [node.target]
    if len(targets) != 1:
        return
    tgt, val = targets[0], node.value
    if isinstance(tgt, ast.Tuple) and isinstance(val, ast.Tuple) and len(tgt.elts) == len(val.elts):
        pairs = list(zip(tgt.elts, val.elts))
    else:
        pairs = [(tgt, val)]
    for t, v in pairs:
        if not isinstance(t, ast.Name) or not t.id.isupper():
            continue
        try:
            expr = js(v, names)
        except Untranslatable as e:
            bad.append(f"line {node.lineno}: {t.id} = {e}")
            continue
        out.append(f"{pad}P.{t.id} = (\"{t.id}\" in over) ? over.{t.id} : {expr};")
        names.add(t.id)


def params_js(path):
    """Return JS source of pfParams(over): the model's constants block, settings overridable."""
    src = Path(path).read_text(encoding="utf-8")
    tree = ast.parse(src)
    names, out, bad = set(), [], []
    for node in tree.body:
        if isinstance(node, (ast.FunctionDef, ast.ClassDef)):
            break
        assign_js(node, names, out, bad, 1)
    if bad:
        raise SystemExit("export_web: cannot translate these values to JS:\n  " + "\n  ".join(bad))
    return "function pfParams(over = {}) {\n  const P = {};\n" + "\n".join(out) + "\n  return P;\n}\n"


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("model")
    ap.add_argument("--js", help="the hand-ported geometry, default <stem>.web.js next to the model")
    ap.add_argument("--out", help="the page, default web/index.html next to the model")
    ap.add_argument("--title", help="page title, default from the model's file name")
    a = ap.parse_args()

    model = Path(a.model).resolve()
    port = Path(a.js) if a.js else model.with_suffix(".web.js")
    out = Path(a.out) if a.out else model.parent / "web" / "index.html"
    if not port.exists():
        raise SystemExit(f"export_web: no {port.name}; port the geometry first (see SKILL.md, 'Browser export')")
    groups, has_device = parse_model(model)
    title = a.title or model.stem.replace("_", " ").capitalize()

    bundle = "\n".join([
        f"// {model.name} for the browser. Generated by export_web.py: edit {port.name} or the .py, not this file.",
        (HERE / "pf_kit.js").read_text(encoding="utf-8"),
        "// Constants and derived sizes, translated from the .py.",
        params_js(model),
        f"const PF_SETTINGS = {json.dumps(groups, ensure_ascii=False)};",
        f"const PF_TITLE = {json.dumps(title)};",
        f"// Geometry, ported by hand in {port.name}.",
        port.read_text(encoding="utf-8"),
        "export { pfKit, pfParams, pfModel, PF_SETTINGS, PF_TITLE };",
        "",
    ])
    out.parent.mkdir(parents=True, exist_ok=True)
    (out.parent / f"{model.stem}.bundle.mjs").write_text(bundle, encoding="utf-8")

    font = (HERE / FONT).read_bytes()
    # The WASM goes into the page itself: a sandboxed viewer (claude.ai, some hosts) blocks fetch,
    # so the page cannot load manifold.wasm from the CDN the way manifold.js would.
    pkg = WEB_DIR / "node_modules" / "manifold-3d"
    if not (pkg / "manifold.wasm").exists():
        raise SystemExit(f"export_web: manifold-3d is not installed: {INSTALL}")
    version = json.loads((pkg / "package.json").read_text())["version"]
    if version != MANIFOLD:
        raise SystemExit(f"export_web: manifold-3d {version} installed, the page needs {MANIFOLD}: {INSTALL}")
    wasm = (pkg / "manifold.wasm").read_bytes()
    page = (HERE / "page.html").read_text(encoding="utf-8")
    page = (page.replace("/*PF_TITLE*/", title)
                .replace("/*PF_FONT*/", base64.b64encode(font).decode())
                .replace("/*PF_WASM*/", base64.b64encode(wasm).decode())
                .replace("/*PF_BUNDLE*/", bundle.replace("</script", "<\\/script")))
    out.write_text(page, encoding="utf-8")
    n = sum(len(g["params"]) for g in groups)
    print(f"wrote {out} ({out.stat().st_size // 1024} KB, {n} settings) and {model.stem}.bundle.mjs")


if __name__ == "__main__":
    main()
