// Run the published page with its normal scene, input handlers and world clock.
const fs = require("node:fs");
const vm = require("node:vm");
const readline = require("node:readline");
const page = fs.readFileSync(process.argv[2], "utf8");
const source = page.split(/<script[^>]*>/).pop().split("</script>")[0];
const handlers = {};
const canvas = {
  style: {}, setAttribute() {}, appendChild() {},
  getContext() {
    return {canvas: this, font: "16px Arial", measureText: text => ({width: text.length * 9})};
  }
};
const context = vm.createContext({
  seed: Number(process.argv[3]),
  document: {
    getElementById: () => canvas, querySelector: () => canvas, createElement: () => canvas, body: canvas
  },
  window: {addEventListener(name, listener) { handlers[name] = listener; }},
  performance: {now: () => 0},
  requestAnimationFrame() {} // The adapter advances the scene explicitly.
});

vm.runInContext("Math.random=()=>((seed=(1664525*seed+1013904223)>>>0)/4294967296);", context);
vm.runInContext(source, context, {filename: "Crab Island", timeout: 3000});
const scene = vm.runInContext("rt", context);

function key(code, down) {
  handlers[down ? "keydown" : "keyup"]({code, preventDefault() {}});
}

// Dismiss all three opening dialogs before the first simulation tick.
for (let i = 0; i < 3; i++) {
  key("Enter", true);
  key("Enter", false);
}

function state() {
  const {player, world, map} = scene;
  const {x, y} = player.sprite;
  return {
    x, y, wood: player.wood, crabs: player.crab,
    hp: Math.floor(player.health * 100) / 100,
    blocks: Object.keys(map.blocks), tile: map.tile(x, y),
    trees: world.treesSprites.filter(t => t.isAlive)
      .map(t => [Math.round(t.x), Math.round(t.y), Math.ceil(t.properties.health)]),
    food: world.crabsSprites.filter(t => t.isAlive).map(t => [Math.round(t.x), Math.round(t.y)])
  };
}

const codes = {w: "KeyW", a: "KeyA", s: "KeyS", d: "KeyD", space: "Space", e: "KeyE"};
function step(action) {
  const [keys, duration = "16"] = action.split(":");
  const held = keys.split("+");
  const updates = Number(duration);
  for (const [name, code] of Object.entries(codes)) key(code, held.includes(name));
  // The plane and smoke particles consume the same random stream as the crabs.
  for (let i = 0; i < updates && scene.player.health >= 0; i++) scene.update();
  return state();
}

module.exports = {state, step};
if (require.main === module) {
  console.log(JSON.stringify(state()));
  readline.createInterface({input: process.stdin}).on("line", action => {
    console.log(JSON.stringify(step(action)));
  });
}
