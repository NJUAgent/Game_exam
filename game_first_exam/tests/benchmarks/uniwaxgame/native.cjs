// Run the complete upstream page independently of island.cjs. The DOM shims
// keep its keyboard, hit testing and requestAnimationFrame callbacks intact.
const fs = require("node:fs");
const vm = require("node:vm");
const script = fs.readFileSync(process.argv[2], "utf8").split("<script>")[1].split("</script>")[0];
const {level, seed, actions, fixedInventory = true} = JSON.parse(fs.readFileSync(0, "utf8"));
const handlers = {};
const draw = new Proxy({}, {get: () => () => ({addColorStop() {}})});
const element = {
  getContext: () => draw,
  getBoundingClientRect: () => ({left: 0, top: 0}),
  addEventListener(name, fn) { if (name === "mousedown") handlers.mousedown = fn; },
  classList: {add() {}, remove() {}}
};
let frame;
const page = vm.createContext({
  innerWidth: 800, innerHeight: 480,
  window: {AudioContext: class {}},
  document: {getElementById: () => element},
  addEventListener(name, fn) { handlers[name] = fn; },
  requestAnimationFrame(fn) { frame = fn; },
  localStorage: {getItem() { return null; }, setItem() {}},
  level, seed, fixedInventory
});
vm.runInContext(script, page);
const run = code => vm.runInContext(code, page);
const starter = run("Te = true; je = seed; ee(level); Qe.slice()");
run("Zt = 0; if (fixedInventory) Qe = [12, 1]; E()");
frame();

function click(x, y) {
  handlers.mousedown({clientX: x, clientY: y, preventDefault() {}});
}

function tool(id) {
  const button = run("dn").find(entry => entry.id === id);
  click(button.x + button.w / 2, button.y + button.h / 2);
}

// Read the page's own highlighted cells for each tool.
run(`function legalActions() {
  if (Ut || jt) return [];
  const saved = [Ht, Wt, Nt];
  Ht = "move";
  E();
  const moves = [...Nt];
  for (let slot = 0; fixedInventory && slot < Qe.length; slot++) {
    V(slot);
    for (const hex of Nt) moves.push("i" + Qe[slot] + "," + hex);
  }
  [Ht, Wt, Nt] = saved;
  if (_t) moves.push("undo");
  return moves;
}`);

function snapshot() {
  return JSON.parse(run(`JSON.stringify({
    items: Qe, level: Ze, width: $e, height: et, player: Tt, shadow: vt,
    gems: mt, key: gt, seals: pt, hasKey: !!kt, enemyKey: !!zt,
    blocked: [...ht], temporary: [...ut], hearts: [...yt],
    moves: legalActions(), mode: nt, won: !!Ut, lost: !!jt, result: Kt
  })`));
}

const states = [snapshot()];
for (const action of actions) {
  if (run("Ut || jt")) break;
  if (action === "undo" || action === "wait") {
    handlers.keydown({key: action === "undo" ? "b" : "x"});
  } else {
    tool("move");
    const parts = action.split(",");
    if (parts[0].startsWith("i")) {
      const id = Number(parts.shift().slice(1));
      tool("item" + run("Qe").indexOf(id));
    }
    const centre = run("b")({q: Number(parts[0]), r: Number(parts[1])});
    click(centre.x, centre.y);
  }
  for (let i = 0; i < 26; i++) frame();
  states.push(snapshot());
}
let carry;
if (run("Ut && Ze < 12")) {
  handlers.keydown({key: "Enter"});
  const hearts = run("Ve");
  const card = run("en[0]");
  handlers.keydown({key: "1"});
  for (let i = 0; i < 48; i++) frame();
  carry = {hearts, card, balance: run("Ve"), next: run("Ze"), items: run("Qe")};
}
console.log(JSON.stringify({starter, states, carry}));
