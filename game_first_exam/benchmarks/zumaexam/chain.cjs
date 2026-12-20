"use strict";

const fs = require("node:fs");
const vm = require("node:vm");
const readline = require("node:readline");

// Select the game's normal constructor instead of starting the browser UI.
const source = fs.readFileSync(process.argv[2], "utf8")
  .replace('"./lib/zuma.js"', '"./lib/game.js"');

function start(seed) {
  let timer = null;
  let frames = 0;
  let pops = 0;
  let largest = 0;
  let hits = 0;
  const math = Object.create(Math);
  math.random = () => {
    seed = (Math.imul(seed, 1664525) + 1013904223) >>> 0;
    return seed / 4294967296;
  };
  const blank = () => {};
  const context = {
    document: {getElementById: () => ({addEventListener: blank, classList: {add: blank, remove: blank}})},
    addEventListener: blank,
    Math: math,
    setTimeout: (callback, ms) => {
      timer = {callback, at: frames + Math.round(60 * ms / 1000)};
    }
  };
  context.window = context;
  const Game = vm.runInNewContext(source, context);
  const game = new Game({canvasEl: {width: Game.DIM_X, height: Game.DIM_Y}});
  game.pauseGame = false;
  const frog = game.addFrog();
  game.myLoop(Game.NUM_BALLS);

  function tick() {
    frames++;
    if (timer && timer.at === frames) {
      const current = timer;
      timer = null;
      current.callback();
    }
    game.step(1000 / 60);
  }
  for (let i = 0; i < 900; i++) tick();
  if (game.balls.length !== 30 || timer) throw Error("Unexpected initial chain");

  function state() {
    return {
      chain: game.balls.map(b => [b.color[0], ...b.pos.map(Math.round)]),
      loaded: frog.nextcolor[0], next: frog.futurecolor[0],
      lead: Math.round(Math.max(0, ...game.balls.map(b => b.percent)) * 10) / 10,
      removed: game.removedBalls, pops, largest, hits,
      left: game.balls.length, lost: game.finished && !game.won, cleared: game.won
    };
  }
  function advance(action) {
    if (game.finished) throw Error("Closed game");
    const previous = game.removedBalls;
    if (action !== "wait") {
      const rad = Number(action) * Math.PI / 180;
      frog.fireBullet({layerX: frog.cx + 300 * Math.cos(rad), layerY: frog.cy + 300 * Math.sin(rad)});
    }
    const before = game.fireball.length;
    for (let i = 0; i < 45 && !game.finished; i++) tick();
    hits += before - game.fireball.length;
    const gain = game.removedBalls - previous;
    if (gain) {
      pops++;
      largest = Math.max(largest, gain);
    }
    return state();
  }
  return {state, advance};
}

module.exports = start;
if (require.main === module) {
  const engine = start(Number(process.argv[3]));
  console.log(JSON.stringify(engine.state()));
  readline.createInterface({input: process.stdin}).on("line", action => {
    console.log(JSON.stringify(engine.advance(action)));
  });
}
