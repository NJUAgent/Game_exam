/** Transpile the pinned upstream viewer modules without bundling a second PIXI. */
const fs = require("node:fs");
const path = require("node:path");
const [typescript, input, output] = process.argv.slice(2);
const ts = require(typescript);

function emit(source, destination) {
  fs.mkdirSync(destination, { recursive: true });
  for (const entry of fs.readdirSync(source, { withFileTypes: true })) {
    const from = path.join(source, entry.name);
    const to = path.join(destination, entry.name);
    if (entry.isDirectory()) {
      emit(from, to);
    } else if (entry.name.endsWith(".ts") && !entry.name.endsWith(".d.ts")) {
      const { outputText } = ts.transpileModule(fs.readFileSync(from, "utf8"), {
        compilerOptions: { module: ts.ModuleKind.ES2015, target: ts.ScriptTarget.ES2021 },
        fileName: entry.name,
      });
      fs.writeFileSync(to.replace(/\.ts$/, ".js"), outputText);
    } else if (entry.name.endsWith(".js") && !entry.name.startsWith(".")) {
      fs.copyFileSync(from, to);
    }
  }
}

emit(input, output);
