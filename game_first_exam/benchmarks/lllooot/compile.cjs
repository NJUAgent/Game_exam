// Compile in a temporary directory. Only the selected source files are emitted.
const fs = require("node:fs");
const path = require("node:path");
const ts = require(path.resolve("typescript.js"));
const [, , output, ...modules] = process.argv;
const options = {
    target: ts.ScriptTarget.ES2020,
    module: ts.ModuleKind.CommonJS,
    esModuleInterop: true,
    newLine: ts.NewLineKind.LineFeed,
};
for (const name of modules) {
    const source = fs.readFileSync(name + ".ts", "utf8");
    const result = ts.transpileModule(source, { compilerOptions: options, reportDiagnostics: true });
    if (result.diagnostics.length) throw new Error(JSON.stringify(result.diagnostics));
    fs.writeFileSync(path.join(output, name + ".js"), result.outputText);
}
