// Headless host for the author's capture mode. Inputs go through native handlers.
import fs from 'node:fs';
import vm from 'node:vm';
import readline from 'node:readline';
import { join } from 'node:path';

const base = process.argv[2];
const courseSeed = Number(process.argv[3] || 42);
if (!Number.isSafeInteger(courseSeed) || courseSeed < 1) throw Error('Bad course seed');
const read = file => fs.readFileSync(join(base, file), 'utf8');
const noop = () => {};
const blank = new Proxy({}, {get: () => noop});
const handlers = new Map();
function element() {
  const target = new EventTarget();
  return Object.assign(target, {
    children: [], parentElement: {style:{}}, style: {setProperty: noop}, dataset: {}, classList: blank, hidden: true,
    textContent: '', innerHTML: '', add: noop, append: noop, appendChild: noop, remove: noop,
    setAttribute: noop, getAttribute: () => null, hasAttribute: () => false, closest: () => null,
    getContext: () => new Proxy({}, {get: () => () => blank}),
    querySelector: () => element(), querySelectorAll: () => [], focus: noop,
    getBoundingClientRect: () => ({left:0,top:0,width:960,height:540}),
    click: () => target.dispatchEvent(new Event('click')),
  });
}
const nodes = new Map();
const doc = {
  body: element(), documentElement: element(), createElement: element,
  createTreeWalker: () => ({nextNode: () => null}), addEventListener: noop,
  querySelectorAll: () => [],
  querySelector: id => {
    if (!nodes.has(id)) nodes.set(id, element());
    return nodes.get(id);
  }
};
let millis = 0;
const context = vm.createContext({
  document: doc, navigator: {language: 'en'}, location: {search: '?capture=1'},
  innerWidth: 960, innerHeight: 540, devicePixelRatio: 1, requestAnimationFrame: noop,
  HTMLButtonElement: class {}, MutationObserver: class {observe(){}}, NodeFilter: {SHOW_TEXT:4},
  performance: {now: () => millis}, matchMedia: () => ({matches:false}),
  addEventListener: (type, fn) => {
    if (!handlers.has(type)) handlers.set(type, []);
    handlers.get(type).push(fn);
  },
});
context.window = context;
// The clock and RNG include scene generation. No assets or persistent profile are loaded.
vm.runInContext(`
  let seed = ${courseSeed};
  Math.random = () => ((seed = (Math.imul(1664525, seed) + 1013904223) >>> 0) / 4294967296);
  const EpochDate = Date;
  Date = class extends EpochDate {
    static now() { return 1796083200000 + Math.floor(performance.now()); }
    constructor(...args) { super(...(args.length ? args : [Date.now()])); }
  };
`, context);
vm.runInContext(read('three.min.js'), context, {filename:'three.min.js'});
context.THREE.WebGLRenderer = class {
  constructor() { this.shadowMap = {}; }
  setPixelRatio() {} setSize() {} setClearColor() {} setViewport() {}
  setScissor() {} setScissorTest() {} render() {}
};
const scripts = Array.from(read('upstream.html').matchAll(/<script>([\s\S]*?)<\/script>/g));
if (scripts.length !== 1) throw Error('Unrecognized release');
// Skip two mesh uploads on CPU. Neither function consumes RNG or updates gameplay.
// The reference check can retain both uploads and compare every exposed field.
let program = scripts[0][1];
if (!process.argv.includes('--full-mesh')) {
  for (const call of ['updateTerrain();', 'updateFar(cx/views.length,cz/views.length-150)']) {
    if (program.split(call).length !== 2) throw Error('Unexpected mesh update');
    program = program.replace(call, 'void 0;');
  }
}
await vm.runInContext(program, context, {filename:'wolf-ridge.js'});
const game = context.__cap;
game.save.mode = 'board';
game.save.muted = true;
game.startGame();
function event(type, code) {
  for (const handler of handlers.get(type)) handler({code, target: doc.body, preventDefault: noop});
}
function frame() {
  millis += 1000 / 30;
  game.tick(1 / 30, false);
}
function ready() {
  if (game.state === 'stage') event('keydown', 'Enter');
  for (let i = 0; i < 60 && game.state === 'count'; i++) frame();
  if (!['play','over'].includes(game.state)) throw Error('Unexpected state ' + game.state);
}
ready();
let held = new Set();
let crashes = 0;
let ticks = 0;
function move(action) {
  const keys = new Set();
  if (action.includes('tap') && held.delete('Space')) event('keyup', 'Space');
  if (action.includes('left')) keys.add('KeyA');
  if (action.includes('right')) keys.add('KeyD');
  if (action.includes('jump') || action.includes('tap')) keys.add('Space');
  if (action.includes('grab')) keys.add('KeyS');
  for (const k of held) if (!keys.has(k)) event('keyup', k);
  for (const k of keys) if (!held.has(k)) event('keydown', k);
  held = keys;
  for (let i = 0; i < 9 && game.state === 'play'; i++) {
    const wasDown = game.P.dead;
    frame();
    if (i === 0 && action.includes('tap')) {
      event('keyup', 'Space');
      held.delete('Space');
    }
    ticks++;
    if (!wasDown && game.P.dead) crashes++;
    if (game.state === 'stage') ready();
  }
}
const q = n => Math.round(n * 1000) / 1000;
function observe() {
  const p = game.P, r = game.run, stage = game.typeAt(p.z);
  const objects = [];
  function add(kind,x,z,radius,height) {
    if (p.z-z >= -2 && p.z-z <= 90 && Math.abs(x) <= 23)
      objects.push([kind,q(x),q(p.z-z),q(radius),q(height)]);
  }
  for (const [kind, meshes] of Object.entries(game.POOLS)) {
    for (const m of meshes) {
      if (!m.visible || m.userData.got || !(m.userData.obs || m.userData.coin)) continue;
      add(kind,m.position.x,m.position.z,m.userData.r ?? 1.6,m.userData.h ?? m.position.y - game.ground(m.position.x,m.position.z));
    }
  }
  for (const a of game.ANI) add(a.type,a.x,a.z,a.r,a.h);
  for (const h of game.HEARTS) if (!h.got) add('heart',h.x,h.z,1.8,h.y-game.ground(h.x,h.z));
  for (const f of game.feats) add(f.t==='k'?'kicker':'mogul',f.x,f.z,f.w ?? f.r,f.h);
  objects.sort((a,b)=>a[2]-b[2]);
  const distance=Math.floor(-p.z);
  return {
    mode:game.save.mode, stage:stage==='valley'?'open':stage, half_width:stage==='ridge'?7:stage==='forest'?11:15,
    x:q(p.x), distance, speed:q(p.v), vx:q(p.vx), height:q(p.y-game.ground(p.x,p.z)),
    vy:q(p.vy), pitch:q(p.pitch), yaw:q(p.yaw), grounded:p.ground, crashed:p.dead, crashes,
    hp:Math.floor(r.hp), points:distance+r.score+r.coins*10, coins:r.coins,
    best:r.bestPts, combo:r.combo, tricks:r.score, objects, over:game.state==='over', ticks,
    avalanche:game.AV.on ? q(game.AV.z-p.z) : null,
  };
}
const print = () => console.log(JSON.stringify(observe()));
print();
for await (const line of readline.createInterface({input:process.stdin})) {
  move(JSON.parse(line));
  print();
}
