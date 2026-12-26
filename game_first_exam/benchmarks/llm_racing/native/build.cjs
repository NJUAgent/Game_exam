require("esbuild").buildSync({
  entryPoints: ["native/worker.ts"], outfile: "worker.cjs", bundle: true,
  platform: "node", format: "cjs", target: "node18",
  alias: {"@bench/sim": "./native/sim/index.ts", "@bench/sandbox": "./native/sandbox.ts"},
  external: ["quickjs-emscripten", "esbuild"], logLevel: "error"
});
