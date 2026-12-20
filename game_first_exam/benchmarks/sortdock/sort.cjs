const vm = require("node:vm");
const page = require("node:fs").readFileSync(process.argv[2], "utf8");
const mod = page.slice(page.indexOf("var r=window.jsfxr,o=window.AFRAME;"), page.indexOf("var p={};function g(t,e)"));
if (!mod.includes("function b()")) throw Error("Unknown release");

function game(seed, level, flexible = false) {
  const ids = new Map(), components = {}, timers = new Set();
  class Element {
    constructor(id) {
      this.attrs = {};
      this.childNodes = [];
      this.classList = { add() {} };
      if (id) this.id = id;
    }
    set id(k) { this.name = k; ids.set(k, this); }
    get id() { return this.name; }
    set innerHTML(t) { this.childNodes = []; }
    setAttribute(k,v) {
      if (k === "id") this.id = v;
      this.attrs[k] = v === "false" ? false : v === "true" ? true : v;
    }
    getAttribute(k) { return this.attrs[k] ?? (k === "rotation" ? {y:0} : null); }
    removeAttribute(k) { delete this.attrs[k]; }
    appendChild(node) { node.parentNode = this; this.childNodes.push(node); }
    addEventListener(name,fn) { this[name] = fn; }
    removeEventListener() {}
  }
  const by = id => ids.get(id) || new Element(id);
  const math = Object.create(Math);
  math.random = () => ((seed = (1664525*seed+1013904223)>>>0) / 4294967296);
  const context = vm.createContext({
    document: {getElementById:by, createElement:()=>new Element()},
    window: {AFRAME:{registerComponent:(k,obj)=>components[k]=obj}},
    Math:math, setInterval:fn=>{timers.add(fn);return fn;},
    clearInterval:fn=>timers.delete(fn), setTimeout:fn=>fn()
  });
  vm.runInContext(mod+';function _(){}', context);
  const init = (id,el) => components[id+"-listener"].init.call({el});
  init("back",new Element());
  const docks = ["france","germany","italy"];
  for (const id of docks) {
    const el = by("dock"+id);
    by(id).appendChild(el);
    init("dock",el);
  }
  context.level = level;
  context.b();
  const tick = () => [...timers].forEach(fn=>fn());
  for (let i=0; i<5; i++) tick();
  let rack = 0;
  const manifest = context.orders.map(b => {
    const i = context.boxs.findIndex(x => x.key === b.key);
    return [b.key, Math.floor(i/6), i%6, b.country];
  });
  if (flexible && new Set(context.boxs.map(b=>b.key)).size !== 36) throw Error("Ambiguous label");
  function hand() {
    return context.in_hand ? context.boxs[Number(context.in_hand.slice(4))].key : null;
  }
  function state() {
    const done = context.nb_order_completed;
    const parcels = context.boxs.slice(rack*6,rack*6+6).map((b,j) =>
      by("box_"+(6*rack+j)).getAttribute("visible") ? b.key : null);
    return {rack, parcels, held:hand(), orders:context.orders.slice(done,done+4).map(b=>b.key),
      done,total:context.nb_orders,score:context.score,seconds:context.timer_countdown};
  }
  function dispatch(dock) {
    // The scheduling variant promotes a requested visible order for this click only.
    // The original dock listener still checks the parcel and country and updates the game.
    const queue = context.orders;
    const head = context.nb_order_completed;
    const label = hand();
    const offset = flexible ? queue.slice(head,head+4).findIndex(b=>b.key===label) : 0;
    if (offset > 0) queue.splice(head,0,queue.splice(head+offset,1)[0]);
    by("dock"+dock).click();
    if (offset > 0 && context.nb_order_completed === head) {
      queue.splice(head+offset,0,queue.splice(head,1)[0]);
    }
  }
  function step(a) {
    // The survey changes only the rack view. Native dispatch time is paused.
    if (a.startsWith("inspect")) {
      rack = Number(a.slice(7));
      return state();
    }
    if (a.startsWith("rack")) rack = Number(a.slice(4));
    if (a.startsWith("pick")) by("box_"+(6*rack+Number(a.slice(4)))).click();
    if (docks.includes(a)) dispatch(a);
    tick();
    return state();
  }
  return {state,step,manifest};
}
if (require.main === module) {
  const params = JSON.parse(process.argv[3]);
  const g = game(...params);
  console.log(JSON.stringify(params[2] ? {...g.state(), manifest:g.manifest} : g.state()));
  require("node:readline").createInterface({input:process.stdin})
    .on("line",a=>console.log(JSON.stringify(g.step(a))));
}
module.exports = game;
