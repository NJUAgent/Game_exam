// Drive the published animation loop and keyboard callbacks, independently of beach.cjs.
const fs = require("node:fs");
const vm = require("node:vm");
const {seed, actions} = JSON.parse(fs.readFileSync(0, "utf8"));
const script = fs.readFileSync(process.argv[2], "utf8").split(/<script[^>]*>/).pop().split("</script>")[0];
const listeners = {};
let now = 0;
let frame;
const canvas = {
  style: {}, setAttribute() {}, appendChild() {},
  getContext() {
    return new Proxy({canvas: this, font: "16px Arial", measureText: s => ({width: s.length * 9})},
      {get: (obj, key) => obj[key] ?? (() => {})});
  }
};
const context = vm.createContext({
  document: {getElementById: () => canvas, querySelector: () => canvas, createElement: () => canvas, body: canvas},
  window: {addEventListener(type, handler) { listeners[type] = handler; }},
  performance: {now: () => now}, requestAnimationFrame(fn) { frame = fn; }
});
let rng = seed;
context.uniform = () => ((rng = (1664525 * rng + 1013904223) >>> 0) / 4294967296);
vm.runInContext("Math.random = uniform", context);
vm.runInContext(script, context);
const game = vm.runInContext("rt", context);
function event(name, code) {
  listeners[name]({code, preventDefault() {}});
}
for (let i = 0; i < 3; i++) {
  event("keydown", "Enter");
  event("keyup", "Enter");
}

function snapshot() {
  const {map, player, world} = game;
  const {x, y} = player.sprite;
  const trees = [], food = [];
  for (const t of world.treesSprites) {
    if (t.isAlive) trees.push([Math.round(t.x), Math.round(t.y), Math.ceil(t.properties.health)]);
  }
  for (const crab of world.crabsSprites) {
    if (crab.isAlive) food.push([Math.round(crab.x), Math.round(crab.y)]);
  }
  return {x, y, trees, food, tile: map.tile(x, y), blocks: Object.keys(map.blocks),
          wood: player.wood, crabs: player.crab, hp: Math.floor(player.health * 100) / 100};
}

const states = [snapshot()];
let keys = [];
for (const action of actions) {
  const [buttons, count] = action.split(":");
  const frames = count === undefined ? 16 : Number(count);
  const next = buttons === "wait" ? [] : buttons.split("+").map(name =>
    name === "space" ? "Space" : "Key" + name.toUpperCase());
  for (const key of keys) if (!next.includes(key)) event("keyup", key);
  for (const key of next) if (!keys.includes(key)) event("keydown", key);
  keys = next;
  for (let i = 0; i < frames && game.player.health >= 0; i++) {
    // A tiny margin prevents binary rounding from dropping an update.
    now += 1000 / 60 + 1e-7;
    const before = game.time;
    frame(now);
    if (game.time !== before + 1) throw new Error("Unexpected animation step");
  }
  states.push(snapshot());
}
console.log(JSON.stringify(states));
