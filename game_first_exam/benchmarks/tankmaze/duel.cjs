const fs = require("node:fs");
const vm = require("node:vm");
const extraMaps = require("./arenas.json");

const source = fs.readFileSync(process.argv[2], "utf8").split("<script>")[1].split("</script>")[0];
const start = source.indexOf("const COLS");
const stop = source.indexOf("function glow(");
if (start < 0 || stop < start) throw new Error("Missing native arena");

// Load the original simulation without the canvas renderer or audio backend.
const launch = vm.runInNewContext(`(function(mode, index, seed, custom){
  const Math = Object.create(globalThis.Math);
  let first = true;
  Math.random = () => {
    if (first) {
      first = false;
      return (index + 0.5) / MAZES.length;
    }
    seed = (1664525 * seed + 1013904223) >>> 0;
    return seed / 4294967296;
  };
  const REDUCED = true, addEventListener = () => {}, cvs = {addEventListener};
  const matchMedia = () => ({matches: false});
  const sfx = new Proxy({}, {get: () => () => {}});
  ${source.slice(start, stop)}

  // Each call has a new map list. Only the expansion replaces the catalog.
  if (custom) MAZES.splice(0, MAZES.length, ...custom);
  startMatch(false, mode);

  function read() {
    return {
      maze: maze.name, grid: maze.rows, mode: AI[mode].name,
      players: tanks.map(t => [t.x, t.y, t.a, canFire(t)]),
      projectiles: shells.map(s => [s.x, s.y, s.vx, s.vy, s.o, s.b, s.life]),
      points: tanks[0].score, against: tanks[1].score, clock, ended: state === "gameover"
    };
  }

  function advance(action) {
    touch.f = action.includes("W");
    touch.b = action.includes("S");
    touch.k = action.includes("F");
    touch.l = action.includes("L");
    touch.r = action.includes("R");
    for (let frame = 0; frame < 60 && state === "play"; frame++) {
      if (frame === 12) touch.l = touch.r = false;
      step(1/60);
    }
    while (state === "roundover") step(1/60);
    return read();
  }

  return {read, advance};
})`);

const nativeCount = 4;
function setup(mode, arena, seed) {
  if (!Number.isInteger(arena) || arena < 0 || arena >= nativeCount + extraMaps.length) {
    throw new RangeError("Unknown arena");
  }
  const expanded = arena >= nativeCount;
  return launch(mode, expanded ? arena - nativeCount : arena, seed, expanded ? extraMaps : null);
}

module.exports = setup;
if (require.main === module) {
  const game = setup(...JSON.parse(process.argv[3]));
  console.log(JSON.stringify(game.read()));
  require("node:readline").createInterface({input: process.stdin}).on("line", action => {
    console.log(JSON.stringify(game.advance(action)));
  });
}
