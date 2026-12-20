// Run the upstream mission scene with fixed timing, seeded entropy and direct key input.
const root = process.env.MISSION404_ROOT || __dirname + "/native";
const balance = require(root + "/gameEngine/gameBalanceOptions");
const generator = require(root + "/generators/levelMapGenerator").default;
const createMissionScene = require(root + "/scenes/missionScene").default;
const readline = require("node:readline");

globalThis.window = {zzfx() {}};
let outcome, scene, level, playerOptions, hyper, frame, entropy;
function capture(obj, key, callback) {
  const fn = obj[key];
  obj[key] = (...args) => {
    const value = fn(...args);
    callback(value);
    return value;
  };
}
capture(balance, "defaultPlayerOptions", value => playerOptions = value);
capture(balance, "defaultHyperEngineOptions", value => hyper = value);
capture(generator, "create", value => level = value);

function reset(seed) {
  entropy = seed;
  Math.random = () => ((entropy = (Math.imul(entropy, 1664525) + 1013904223) >>> 0) / 4294967296);
  outcome = "active";
  frame = 0;
  globalThis.game = {
    missionCount: 1,
    gameOver() {outcome = "lost";},
    missionCompleted() {outcome = "won";},
  };
  scene = createMissionScene();
}

function report(map) {
  const player = scene.cameraLookTarget;
  const live = sprites => sprites.filter(s => s.isAlive()).map(s => [s.x, s.y]);
  return {
    x: player.x, y: player.y, oxygen: playerOptions.playerTime, outcome, frame,
    cards: live(level.cardsCollectibles), timers: live(level.timerCollectibles),
    engines: live(level.hyperEngineCollectibles), charges: hyper.hyperEngineCharges,
    ready: hyper.isHyperEngineReady, boosting: hyper.hyperEngineEnabled,
    ...(map && {terrain: level.worldFullMap.map(row => row.map(t => t === 1 ? "#" : ".").join("")),
                mines: live(level.minesEnemies)}),
  };
}

function advance(action) {
  globalThis.keys = new Set(action.split("+"));
  const player = scene.cameraLookTarget;
  const {x, y} = player;
  for (let i = 0; i < 20 && outcome === "active"; i++) {
    scene.update(1 / 60);
    frame++;
    if (Math.abs(x - player.x) + Math.abs(y - player.y) >= 40) break;
  }
}

readline.createInterface({input: process.stdin}).on("line", line => {
  const request = JSON.parse(line);
  if ("seed" in request) reset(request.seed);
  else advance(request.action);
  console.log(JSON.stringify(report("seed" in request)));
});
