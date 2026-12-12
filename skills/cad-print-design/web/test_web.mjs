// Build a browser-exported model in Node and print each part's size, volume and genus,
// to compare with smlibpy (check_part.py prints the same) before trusting the page.
// Usage: node test_web.mjs <stem>.bundle.mjs ['{"TEXTURE": 3, "TEXT": "BIN"}'] [--stl outdir] [--json sizes.json]
// Needs manifold-3d and opentype.js in PF_WEB_DIR (default ~/.cache/printforge/web):
//   npm install --prefix ~/.cache/printforge/web manifold-3d@3.5.5 opentype.js@1.3.4
import { readFileSync, writeFileSync, mkdirSync } from "node:fs";
import { createRequire } from "node:module";
import { homedir } from "node:os";
import { join, resolve, dirname } from "node:path";
import { fileURLToPath, pathToFileURL } from "node:url";

const dir = process.env.PF_WEB_DIR || join(homedir(), ".cache", "printforge", "web");
const args = process.argv.slice(2);
const stlAt = args.indexOf("--stl");
const stlDir = stlAt >= 0 ? args.splice(stlAt, 2)[1] : null;
const jsonAt = args.indexOf("--json");
const jsonOut = jsonAt >= 0 ? args.splice(jsonAt, 2)[1] : null;
const [bundlePath, overJson] = args;
const over = overJson ? JSON.parse(overJson) : {};

const Module = (await import(pathToFileURL(join(dir, "node_modules/manifold-3d/manifold.js")))).default;
const opentype = createRequire(join(dir, "package.json"))("opentype.js");
const M = await Module();
M.setup();
const { pfKit, pfParams, pfModel } = await import(pathToFileURL(resolve(bundlePath)));

const here = dirname(fileURLToPath(import.meta.url));
const pf = pfKit(M);
const buf = readFileSync(join(here, "Lato-Regular.ttf"));
pf.font = opentype.parse(buf.buffer.slice(buf.byteOffset, buf.byteOffset + buf.byteLength));

const t0 = performance.now();
const model = pfModel(pfParams(over), pf);
const ms = performance.now() - t0;
for (const [name, part] of Object.entries(model.parts)) {
  const b = part.boundingBox(), s = b.max.map((v, i) => (v - b.min[i]).toFixed(1));
  console.log(`${name.padEnd(6)} ${s.join(" x ")} mm  ${(part.volume() / 1000).toFixed(2)} cm3  genus ${part.genus()}` +
              `  ${part.numTri()} tris  status ${part.status()}`);
  if (stlDir) {
    mkdirSync(stlDir, { recursive: true });
    const p = pf.forPrint((model.printParts && model.printParts[name]) || part, model.printFlip && model.printFlip[name]);
    writeFileSync(join(stlDir, `${name}.stl`), stl(p));
  }
}
console.log(`built in ${ms.toFixed(0)} ms`);
if (jsonOut) {
  // Each part's size, and the size of the assembly, for the index page.
  const lo = [Infinity, Infinity, Infinity], hi = [-Infinity, -Infinity, -Infinity], parts = [];
  for (const [name, part] of Object.entries(model.parts)) {
    const b = part.boundingBox();
    b.min.forEach((v, i) => { lo[i] = Math.min(lo[i], v); hi[i] = Math.max(hi[i], b.max[i]); });
    parts.push({ name, size: b.max.map((v, i) => +(v - b.min[i]).toFixed(1)), volume: +(part.volume() / 1000).toFixed(2) });
  }
  writeFileSync(jsonOut, JSON.stringify({ parts, size: hi.map((v, i) => +(v - lo[i]).toFixed(1)), ms: Math.round(ms) }, null, 1));
}
const bad = Object.entries(model.parts).filter(([, p]) => p.status() !== "NoError" || !(p.volume() > 0));
if (bad.length) { console.error("broken parts: " + bad.map(([n]) => n).join(", ")); process.exit(1); }

function stl(part) {
  const m = part.getMesh(), n = m.triVerts.length / 3, out = Buffer.alloc(84 + 50 * n);
  out.writeUInt32LE(n, 80);
  for (let t = 0; t < n; t++) {
    const o = 84 + 50 * t;
    for (let k = 0; k < 3; k++) {
      const v = m.triVerts[3 * t + k] * m.numProp;
      for (let j = 0; j < 3; j++) out.writeFloatLE(m.vertProperties[v + j], o + 12 + 12 * k + 4 * j);
    }
  }
  return out;
}
