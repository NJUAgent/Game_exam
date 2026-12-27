// Run with Node from a checkout containing the reference routes and pinned page.
// Set TANKMAZE_PATH to the directory containing index.html outside the image.
const assert = require("node:assert/strict");
const {execFileSync} = require("node:child_process");
const {createHash} = require("node:crypto");
const fs = require("node:fs");
const path = require("node:path");
const vm = require("node:vm");

const root = path.resolve(__dirname, "../../..");
const benchmark = path.join(root, "benchmarks/tankmaze");
const page = path.join(process.env.TANKMAZE_PATH || "/opt/tankmaze", "index.html");
const {targets, names, modes, digest} = JSON.parse(execFileSync("python3", ["-B", "-c", `
import json, metric_rules as rules, runtime_files
print(json.dumps(dict(targets=rules.TARGETS, names=rules.MAPS + rules.EXTRA_MAPS,
                      modes=rules.MODES, digest=runtime_files.DIGEST)))
`], {cwd: benchmark, encoding: "utf8"}));
const html = fs.readFileSync(page, "utf8");
assert.equal(createHash("sha256").update(html).digest("hex"), digest);
const script = new vm.Script(html.match(/<script>([\s\S]*?)<\/script>/)[1], {filename: "index.html"});
const extras = JSON.parse(fs.readFileSync(path.join(benchmark, "arenas.json"), "utf8"));
process.argv[2] = page; // duel.cjs reads its page argument at module load.
const setup = require(path.join(benchmark, "duel.cjs"));

const keys = {W: "KeyW", S: "KeyS", L: "KeyA", R: "KeyD", F: "Space"};

function nativeGame(mode, arena, seed) {
  // Load the complete inline script. The canvas and audio device are absent.
  // Drive the original step(dt) at 60 Hz without wall-clock or rendering jitter.
  const events = {};
  const canvas = {addEventListener() {}, getContext: () => ({setTransform() {}})};
  const context = vm.createContext({
    window: {}, document: {getElementById: () => canvas},
    innerWidth: 800, innerHeight: 480, devicePixelRatio: 1,
    matchMedia: query => ({matches: query.includes("prefers-reduced-motion")}),
    performance: {now: () => 0}, requestAnimationFrame() {},
    addEventListener(type, fn) { events[type] = fn; },
  });
  script.runInContext(context);
  const game = vm.runInContext(`({
    MAZES, step,
    get phase() { return state; },
    read() {
      return {
        maze: maze.name, grid: maze.rows, mode: AI[aiLevel].name,
        players: tanks.map(t => [t.x, t.y, t.a, canFire(t)]),
        projectiles: shells.map(s => [s.x, s.y, s.vx, s.vy, s.o, s.b, s.life]),
        points: tanks[0].score, against: tanks[1].score, clock, ended: state === "gameover"
      };
    }
  })`, context);
  assert.equal(game.phase, "title");
  assert.equal(game.MAZES.length, 4);
  if (arena >= 4) game.MAZES.push(...extras);
  // Seed only after the title screen has loaded. The first draw chooses the map.
  let selectMap = true;
  vm.runInContext("Math", context).random = () => {
    if (selectMap) {
      selectMap = false;
      return (arena + 0.5) / game.MAZES.length;
    }
    seed = (Math.imul(seed, 1664525) + 1013904223) >>> 0;
    return seed / 2 ** 32;
  };
  const press = code => events.keydown({code, repeat: false, preventDefault() {}});
  const release = code => events.keyup({code});
  const digit = "Digit" + (mode + 1);
  press(digit);
  release(digit);
  assert.equal(game.phase, "play");

  function advance(action) {
    const held = action === "idle" ? [] : [...action].map(button => keys[button]);
    held.forEach(press);
    for (let tick = 1; tick <= 60 && game.phase === "play"; tick++) {
      game.step(1 / 60);
      if (tick === 12) {
        release("KeyA");
        release("KeyD");
      }
    }
    held.forEach(release);
    for (let tick = 0; game.phase === "roundover"; tick++) {
      assert.ok(tick < 100, "round failed to resume after 1.6 seconds");
      game.step(1 / 60);
    }
    return game.read();
  }
  return {read: game.read, advance};
}

// Also test reversals, releases and non-winning trajectories on every layout.
const mixed = ["idle", "W", "WF", "WL", "WLF", "WR", "WRF", "S", "SF",
               "SL", "SLF", "SR", "SRF", "L", "LF", "R", "RF", "F"];

function compare(family, settings, input, actions) {
  const [mode, arena, seed] = settings;
  const native = nativeGame(...settings);
  const duel = setup(...settings);
  const trace = createHash("sha256");
  let step = 0;
  function check(action, expected, actual) {
    // Drop VM-specific object prototypes while preserving full numeric precision.
    assert.deepEqual(structuredClone(actual), structuredClone(expected),
      `${family} ${input} step ${step} (${action})`);
    trace.update(JSON.stringify([action, actual]));
  }
  let state = duel.read();
  check("initial", native.read(), state);
  assert.equal(state.mode, modes[mode]);
  assert.equal(state.maze, names[arena]);
  assert.equal(state.clock, 120);
  while (!state.ended && step < 155) {
    const action = actions[step % actions.length];
    assert.ok(mixed.includes(action), `${family} missing or invalid action at ${step}`);
    step++;
    state = duel.advance(action);
    check(action, native.advance(action), state);
  }
  assert.ok(state.ended, family);
  assert.ok(state.clock === 0 || Math.max(state.points, state.against) === 10);
  if (input === "reference") {
    assert.equal(step, actions.length, family);
    assert.deepEqual([state.points, state.against], [10, 0], family);
  }
  console.log(JSON.stringify({
    family, mode: state.mode, maze: state.maze, seed, input,
    actions: step, points: state.points, against: state.against, clock: state.clock,
    ended: state.ended, trace_sha256: trace.digest("hex")
  }));
  return {step, expired: state.clock === 0};
}

const pairs = new Set();
const steps = {reference: 0, mixed: 0, idle: 0};
let expirations = 0;
for (const [family, settings] of Object.entries(targets)) {
  pairs.add(settings.slice(0, 2).join("/"));
  const task = path.join(root, "tasks/tankmaze", `tankmaze-${family}-i01-standard`);
  const route = JSON.parse(fs.readFileSync(path.join(task, "solution/route.json"), "utf8"));
  for (const [input, actions] of Object.entries({reference: route, mixed, idle: ["idle"]})) {
    const result = compare(family, settings, input, actions);
    steps[input] += result.step;
    if (result.expired) expirations++;
  }
}
assert.equal(pairs.size, 24);
assert.equal(Object.keys(targets).length, 24);
assert.ok(expirations > 0, "missing clock expiry coverage");
console.log(JSON.stringify({page_sha256: digest, scenarios: pairs.size, steps, expirations}));
