'use strict';

const fs = require('node:fs');
const path = require('node:path');

// Only these plane/world capabilities cross the WASM boundary, as JSON values.
const callbacks = ['onStart', 'onArrival', 'onDepartureReady', 'onTick', 'onConflict'];
const arities = [1, 2, 2, 1, 3];
const planeFields = ('id kind state x y heading speed cleared isAirborne entry exit scheduledAt waited '
  + 'fuelBurned distanceToRunway vector target eta').split(' ');
const planeMethods = ['clearToLand', 'clearForTakeoff', 'hold', 'resume', 'flyTo', 'setSpeed'];
const groups = ['planes', 'arrivals', 'departures', 'waiting'];
const worldFields = ['time', 'fixes', 'finalFix', 'separation', 'width', 'height'];
const runwayFields = ['name', 'threshold', 'end', 'isClear'];

// Serialized into the guest realm; receives no native object, function or prototype.
function facade(rpc, callbacks, planeFields, planeMethods, groups, worldFields, runwayFields) {
  const parse = JSON.parse, stringify = JSON.stringify;
  const bridge = (...args) => parse(rpc(stringify(args)));
  const field = (object, name, get) => Object.defineProperty(object, name, {enumerable: true, get});
  const cache = new Map();
  function plane(id) {
    if (id === null) return null;
    if (cache.has(id)) return cache.get(id);
    const result = {};
    for (const key of planeFields) field(result, key, () => bridge('plane', id, key));
    for (const key of planeMethods) result[key] = (...args) => bridge('command', id, key, args.slice(0, 2));
    result.distanceTo = other => Math.sqrt((result.x - other?.x) ** 2 + (result.y - other?.y) ** 2);
    result.toString = () => id;
    result.toJSON = () => ({id, kind:result.kind, state:result.state,
      x:+result.x.toFixed(2), y:+result.y.toFixed(2), speed:result.speed});
    cache.set(id, result);
    return result;
  }
  const runway = {};
  for (const key of runwayFields) field(runway, key, () => bridge('runway', key));
  field(runway, 'occupiedBy', () => plane(bridge('occupied')));
  const world = {runway, find: id => plane(bridge('find', id))};
  for (const key of worldFields) field(world, key, () => bridge('world', key));
  for (const key of groups) field(world, key, () => bridge('group', key).map(plane));
  const Tower = class {};
  for (const name of callbacks) Tower.prototype[name] = () => {};
  globalThis.Date = undefined;
  Math.random = () => bridge('random');
  const console = Object.fromEntries(['log', 'info', 'warn', 'error', 'debug', 'table'].map(k => [k, () => {}]));
  const compile = Function;
  let tower;
  return (name, payload) => {
    if (name === 'init') {
      const Cls = compile('Tower', 'console', payload + '\n;return MyTower;')(Tower, console);
      if (typeof Cls !== 'function' || !(Cls.prototype instanceof Tower)) throw new TypeError('expected MyTower extends Tower');
      tower = new Cls();
    } else {
      const args = parse(payload).map(plane);
      if (typeof tower[name] === 'function') tower[name](...args, world);
    }
  };
}

async function simulate(engine, level, code, observeFrame) {
  const {getQuickJS} = require('quickjs-emscripten');
  const qjs = await getQuickJS();
  const runtime = qjs.newRuntime();
  runtime.setMemoryLimit(24 * 1024 * 1024);
  runtime.setMaxStackSize(512 * 1024);
  const deadline = performance.now() + 10000;
  let timedOut = false, state, random, runner, bootstrapFailed = false;
  const expired = () => (timedOut ||= performance.now() > deadline);
  runtime.setInterruptHandler(expired);
  const vm = runtime.newContext();
  function read(op, id, key, args) {
    if (op === 'random') return random();
    if (!state) return null;
    if (op === 'world' && worldFields.includes(id)) return state[id];
    if (op === 'runway' && runwayFields.includes(id)) return state.runway[id];
    if (op === 'occupied') return state.runway.occupiedBy?.id;
    if (op === 'group' && groups.includes(id)) return state[id].map(p => p.id);
    if (typeof id !== 'string') return null;
    const plane = state.find(id);
    if (op === 'find') return plane?.id;
    if (plane && op === 'plane' && planeFields.includes(key)) return plane[key];
    if (plane && op === 'command' && planeMethods.includes(key) && Array.isArray(args)) {
      return plane[key](args[0], args[1]);
    }
    return null;
  }
  const rpc = vm.newFunction('rpc', input => {
    if (!expired() && vm.typeof(input) === 'string') {
      const wire = vm.getString(input);
      try {
        const args = wire.length <= 4096 ? JSON.parse(wire) : null;
        if (Array.isArray(args)) return vm.newString(JSON.stringify(read(...args) ?? null));
      } catch { /* A bad guest argument has no trusted side effects. */ }
    }
    return vm.newString('null');
  });
  vm.setProp(vm.global, '__rpc', rpc);
  rpc.dispose();
  const api = [callbacks, planeFields, planeMethods, groups, worldFields, runwayFields];
  try {
    runner = vm.unwrapResult(vm.evalCode(
      `(${facade})(globalThis.__rpc, ...${JSON.stringify(api)})`, 'tower-api.js'));
    vm.evalCode('delete globalThis.__rpc').dispose();
    // Only this trusted template executes in Node's native factory. Guest code stays in WASM.
    global.__holdingDispatch = (name, args, rng) => {
      if (expired() || bootstrapFailed) return;
      random = rng;
      const payload = name === 'init' ? code : JSON.stringify(args.slice(0, -1).map(p => p.id));
      if (name !== 'init') state = args[args.length - 1];
      const method = vm.newString(name), data = vm.newString(payload);
      const reply = vm.callFunction(runner, vm.undefined, method, data);
      method.dispose();
      data.dispose();
      if (reply.error) {
        reply.error.dispose(); // Do not inspect attacker-controlled objects or error accessors.
        if (name === 'init') bootstrapFailed = true;
        else throw new Error('MyTower callback failed');
      } else reply.value.dispose();
    };
    const trustedCode = `class MyTower extends Tower {
      constructor() { super(); global.__holdingDispatch('init', [], Math.random); }
      ${callbacks.map((name, i) => `${name}(...args) {
        global.__holdingDispatch('${name}', args.slice(0, ${arities[i]}), Math.random);
      }`).join('\n')}
    }`;
    const sim = engine.createSim(level, trustedCode);
    observeFrame(sim);
    while (!sim.finished && !bootstrapFailed && !expired()) {
      sim.step(5);
      sim.drainLogs();
      observeFrame(sim);
    }
    if (timedOut) return {status: 'controller_timeout', result: null};
    if (bootstrapFailed) return {status: 'invalid_controller', result: null};
    return {status: 'native_result', result: sim.result()};
  } finally {
    delete global.__holdingDispatch;
    runner?.dispose();
    vm.dispose();
    runtime.dispose();
  }
}

async function main() {
  const [mode, native, id, replay] = process.argv.slice(2);
  const level = require(path.resolve(native, 'js/levels.js')).levels.find(l => l.id === id);
  const simPath = path.resolve(native, 'js/sim.js');
  const engine = require(simPath)();
  const {C, RWY, FAF, FIXES} = engine;
  if (mode === 'scenario') {
    return {assignment: id, name: level.name, seed: level.seed, schedule: level.flights,
      rules: {separation_nm: C.SEP, landing_s: C.LAND_ROLL, takeoff_s: C.TAKEOFF_ROLL, overtime_s: C.OVERTIME},
      airport: {width: C.W, height: C.H, runway: RWY, final: FAF, fixes: FIXES}};
  }
  const frames = [];
  const verdict = await simulate(engine, level, fs.readFileSync(0, 'utf8'), sim => {
    if (replay) frames.push(sim.snapshot());
  });
  if (replay && frames.length) {
    try {
      // Only upstream JS and trusted snapshots go into the offline page, never contestant text.
      const render = fs.readFileSync(path.resolve(native, 'js/render.js'), 'utf8');
      const player = fs.readFileSync(path.join(__dirname, 'replay.html'), 'utf8');
      const html = player.replace('/* NATIVE_SCRIPTS */', () => fs.readFileSync(simPath, 'utf8') + '\n' + render)
        .replace('/* REPLAY_DATA */ null', () => JSON.stringify({name: level.name, frames, verdict}));
      fs.writeFileSync(replay + '.tmp', html);
      fs.renameSync(replay + '.tmp', replay);
    } catch (error) {
      console.error('Radar replay unavailable:', error.message);
    }
  }
  return verdict;
}

main().then(result => console.log(JSON.stringify(result))).catch(error => {
  console.error(error);
  process.exitCode = 1;
});
