// Preserve all game logic. Replace only the canvas, input, scene lifecycle and sound API.
const fs = require("node:fs");
const path = require("node:path");
const ts = require(path.resolve("compiler/lib/typescript.js"));
const root = "upstream/src/js";
const shims = {
  "gameEngine/game.ts": "exports.default = {getInstance: () => globalThis.game};",
  "scenes/gameScene.ts": "exports.createScene = options => options;",
  "utils/textUtil.ts": "exports.createText = text => ({text});",
};
fs.mkdirSync("native/node_modules", {recursive: true});
fs.writeFileSync("native/node_modules/kontra.js", [
  "exports.Sprite = options => ({ttl: Infinity, isAlive() {return this.ttl > 0;}, ...options});",
  "exports.keyPressed = key => globalThis.keys.has(key);",
].join("\n"));
for (const dir of fs.readdirSync(root)) {
  const base = path.join(root, dir);
  if (!fs.statSync(base).isDirectory()) continue;
  fs.mkdirSync(path.join("native", dir), {recursive: true});
  for (const file of fs.readdirSync(base)) {
    if (!file.endsWith(".ts")) continue;
    const name = path.join(dir, file);
    const source = fs.readFileSync(path.join(root, name), "utf8");
    const output = shims[name] || ts.transpileModule(source, {
      compilerOptions: {target: ts.ScriptTarget.ES2020, module: ts.ModuleKind.CommonJS}
    }).outputText;
    fs.writeFileSync(path.join("native", name.slice(0, -3) + ".js"), output);
  }
}
