/* Vypíše (JSON) všechny věty, které appka umí říct, i s názvem souboru.
   Načte data.js + app.js v izolovaném kontextu s maketou prohlížeče;
   start appky tu spadne na chybějícím DOM, ale funkce už jsou definované.
   Použití: node tools/voice/phrases.mjs > phrases.json */
import fs from "node:fs";
import path from "node:path";
import vm from "node:vm";
import { fileURLToPath } from "node:url";

const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "../..");
const stub = () => new Proxy(function () {}, {
  get: (_, k) => (k === Symbol.toPrimitive ? () => "" : stub()),
  apply: () => stub(),
  construct: () => stub()
});
const ctx = {
  console, navigator: { userAgent: "node" }, document: stub(),
  localStorage: { getItem: () => null, setItem() {} },
  location: { hash: "#/", replace() {} },
  setInterval() {}, setTimeout() {}, addEventListener() {}, scrollTo() {}
};
ctx.window = ctx;
vm.createContext(ctx);
for (const f of ["data.js", "figures.js", "app.js"]) {
  try {
    vm.runInContext(fs.readFileSync(path.join(root, f), "utf8"), ctx, { filename: f });
  } catch (err) {
    if (f !== "app.js") throw err;
  }
}
const texts = vm.runInContext("voiceCatalog()", ctx);
const out = texts.map(text => ({ hash: vm.runInContext(`voiceHash(${JSON.stringify(text)})`, ctx), text }));
if (new Set(out.map(o => o.hash)).size !== out.length) throw new Error("kolize hashů");
process.stdout.write(JSON.stringify(out, null, 1) + "\n");
