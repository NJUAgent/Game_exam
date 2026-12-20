// Headless controller for the original game. Game.update owns all scoring and turns.
import { createInterface } from 'node:readline';
import { pathToFileURL } from 'node:url';

const load = path => import(pathToFileURL(process.argv[2] + '/' + path + '.js'));
const { Game } = await load('src/Game');
const { Conveyor } = await load('src/entities/Conveyor');
const { StateMachine } = await load('src/core/StateMachine');
const { InputManager } = await load('src/core/InputManager');
const { AISystem } = await load('src/systems/AISystem');
const { Group } = await load('node_modules/three/build/three.module');

let seed = Number(process.argv[3]);
Math.random = () => ((seed = (Math.imul(seed, 1664525) + 1013904223) >>> 0) / 4294967296);
const nop = () => {};
globalThis.window = { addEventListener: nop };
if (!globalThis.navigator) globalThis.navigator = {};
const scene = new Group();
const game = Object.assign(Object.create(Game.prototype), {
  sm: new StateMachine(), input: new InputManager(), ai: new AISystem(),
  scene: { scene, belt: new Group() }, conveyor: new Conveyor(scene),
  audio: { unlock: nop, play: nop, update: nop }, particles: { update: nop, burst: nop },
  ui: { render: nop, popup: nop, flash: nop }, camera: nop, persist: nop,
  save: { selected: 0, unlocked: [], highScore: 0, bestCombo: 0, wins: 0 },
  cats: [], time: 0
});
let ticks = 0, wasabiHits = 0, golden = 0;
const bites = [];
game.completeBite = function (cat, dish) {
  Game.prototype.completeBite.call(this, cat, dish);
  if (cat !== this.player) return;
  if (dish.hazard) wasabiHits++;
  if (dish.name === 'Golden') golden++;
  bites.push([ticks, dish.name, cat.score, cat.combo.count]);
};
game.start();
while (game.sm.state === 'COUNTDOWN') game.update(1 / 60);
function status() {
  const p = game.player;
  const cats = game.cats.map(c => ({
    name: c.data.name, x: c.root.position.x, z: c.root.position.z,
    vx: c.velocity.x, vz: c.velocity.y, facing: c.facing, score: c.score,
    busy: c.eating, wasabi: c.wasabi, catnip: c.catnip, stunned: c.stun
  }));
  const plates = game.conveyor.plates.map(({ group, type }) => [
    group.position.x, group.position.z, type?.name ?? null, type?.value ?? 0
  ]);
  const done = game.sm.state === 'FINISHED';
  const rank = done ? game.ranking.indexOf(p) + 1 : 1 + cats.filter(c => c.score > p.score).length;
  return { ticks, done, rank, plates, cats, score: p.score, eaten: p.eaten, best: p.bestCombo,
    chain: p.combo.count, last: p.combo.category, left: Math.max(0, 4 + p.combo.time - game.elapsed),
    golden, wasabiHits, cooldown: p.cooldown, lucky: p.lucky ?? 0, magnet: p.magnet ?? 0,
    bite: bites.at(-1) ?? null };
}
function play(action) {
  const [heading, boost, eat] = action;
  const a = heading * Math.PI / 8;
  game.input.touch = heading < 0 ? { x: 0, y: 0 } : { x: Math.cos(a), y: Math.sin(a) };
  if (boost) game.input.tap('ShiftLeft');
  for (let i = 0; i < 15 && game.sm.state === 'PLAYING'; i++) {
    if (eat && i === 14) game.input.tap('Space');
    ticks++;
    game.update(1 / 60);
  }
}
function send() {
  console.log(JSON.stringify(status(), (_, v) => typeof v === 'number' ? +v.toFixed(5) : v));
}
send();
for await (const line of createInterface({ input: process.stdin })) {
  play(JSON.parse(line));
  send();
}
