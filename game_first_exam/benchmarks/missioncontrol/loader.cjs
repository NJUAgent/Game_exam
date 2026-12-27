// Import the unmodified TypeScript modules from the read-only game installation.
// Transpile only in memory and satisfy the application's @/ path alias.
const fs = require("node:fs");
const path = require("node:path");
const crypto = require("node:crypto");
const ts = require("typescript");
const root = process.env.RCB_MISSIONCONTROL_SRC || "/opt/game";
const pins = require("./upstream.json");
const cache = new Map();

function load(name, directory = "") {
  if (["zustand", "zustand/middleware"].includes(name)) return require(name);
  const file = path.posix.join(name.startsWith("@/") ? "" : directory, name.replace(/^@\//, "")) + ".ts";
  if (!Object.hasOwn(pins, file)) throw Error("Unexpected upstream dependency: " + file);
  if (cache.has(file)) return cache.get(file);
  const source = fs.readFileSync(path.join(root, file));
  if (crypto.createHash("sha256").update(source).digest("hex") !== pins[file]) {
    throw Error("Mission Control game version mismatch");
  }
  const code = ts.transpileModule(source.toString(), {
    compilerOptions: {target: ts.ScriptTarget.ES2020, module: ts.ModuleKind.CommonJS},
  }).outputText;
  const values = {};
  cache.set(file, values);
  const importLocal = key => load(key, path.posix.dirname(file));
  new Function("exports", "require", code)(values, importLocal);
  return values;
}

module.exports = load;
