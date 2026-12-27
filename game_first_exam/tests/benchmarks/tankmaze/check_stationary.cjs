// Optional design check. Use fresh gameplay streams outside the scored draw.
const assert = require("node:assert/strict");
const path = require("node:path");
process.argv[2] = path.join(process.env.TANKMAZE_PATH || "/opt/tankmaze", "index.html");
const setup = require("../../../benchmarks/tankmaze/duel.cjs");
const maps = require("../../../benchmarks/tankmaze/arenas.json");

function aimAndFire(state) {
  const [[x, y, angle], [tx, ty]] = state.players;
  const delta = Math.atan2(ty - y, tx - x) - angle;
  const turn = Math.atan2(Math.sin(delta), Math.cos(delta));
  if (Math.abs(turn) < 0.3) return "F";
  return turn > 0 ? "RF" : "LF";
}

const policies = {idle: () => "idle", fire: () => "F", track: aimAndFire};
for (const [name, decide] of Object.entries(policies)) {
  let matches = 0, wins = 0, draws = 0, positive = 0, sum = 0;
  for (const [index, map] of maps.entries()) {
    for (let mode = 0; mode < 3; mode++) {
      for (let seed = 9301; seed <= 9320; seed++) {
        const game = setup(mode, index + 4, seed);
        let state = game.read();
        assert.equal(state.maze, map.name);
        for (let step = 0; step < 155 && !state.ended; step++) {
          state = game.advance(decide(state));
        }
        assert.ok(state.ended, "unfinished match");
        const {points, against} = state;
        matches++;
        if (points > against) wins++;
        if (points === against) draws++;
        if (points > 0) positive++;
        sum += points / Math.max(1, points + against);
      }
    }
  }
  console.log(JSON.stringify({name, matches, wins, draws, positive, mean: 100 * sum / matches}));
  assert.equal(matches, 240);
  assert.equal(wins + draws, 0);
}
