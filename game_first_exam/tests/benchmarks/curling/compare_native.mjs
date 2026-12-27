import assert from "node:assert/strict";
import fs from "node:fs";
import path from "node:path";
import {pathToFileURL} from "node:url";
import {Match} from "../../../benchmarks/curling/native.mjs";

const load = name => import(pathToFileURL(path.join(process.env.RCB_CURLING_SRC, "src", name)));
const game = await load("game/state.js");
const {createLoop} = await load("game/loop.js");
const {AIM_LIMIT} = await load("game/delivery.js");
const dt = 1000 / 120;

function checkState(reference, actual) {
  for (const key of ["mode", "aimX", "spin", "selectedWeight", "powerCharge", "powerDirection",
    "pebbleWear", "deliveredTouched", "challengeMedal", "challengeResult", "challengeSummary"]) {
    assert.equal(actual[key], reference[key], key);
  }
  assert.equal(actual.stones.length, reference.stones.length);
  reference.stones.forEach((stone, i) => {
    for (const key of ["team", "x", "y", "vx", "vy", "omega", "inPlay", "removed", "moving"]) {
      assert.equal(actual.stones[i][key], stone[key], key);
    }
  });
}

// Drive the upstream state API directly, without using the event bridge.
function prepare(state, action, value) {
  switch (action) {
    case "aim": {
      const x = (Number(value) / (AIM_LIMIT * 1000) + 1) / 2;
      return game.setAim(state, (x * 2 - 1) * AIM_LIMIT);
    }
    case "weight": return game.setWeightPreset(state, value);
    case "spin": return game.setSpin(state, Number(value));
    case "arm": return game.armCharge(state);
    case "charge": return game.beginCharge(state);
    case "release": return game.releaseShot(state);
    case "coast":
    case "sweep": return;
    default: throw Error("Unrecognized reference control");
  }
}

const runs = JSON.parse(fs.readFileSync(0, "utf8"));
let frames = 0, medals = 0, sweeps = 0;
for (const {events, actions, thresholds} of runs) {
  const native = game.createGameState();
  const loop = createLoop(native, {aiPlanner: {}});
  const match = new Match();
  const singleFrames = new Match();
  let index = 0;
  for (const action of actions) {
    const [name, value] = action.split(" ");
    if (name === "aim") {
      game.seedChallenge(native, events[index]);
      loop.step(dt);
      const sheet = match.load(events[index]);
      singleFrames.load(events[index]);
      assert.deepEqual(sheet.thresholds, thresholds[index]);
      checkState(native, match.state);
    }
    prepare(native, name, value);
    const step = match.step(action);
    assert.ok(step.applied);
    if (name === "charge" || name === "sweep" || name === "coast") {
      const charging = name === "charge";
      if (name === "sweep") sweeps++;
      if (charging) singleFrames.step("charge 0");
      for (let i = 0; i < Number(value) && native.mode !== "result"; i++) {
        native.sweeping = name === "sweep";
        loop.step(dt);
        singleFrames.step(name + " 1");
        checkState(native, singleFrames.state);
        frames++;
      }
      native.sweeping = false;
    } else {
      singleFrames.step(action);
    }
    checkState(native, match.state);
    checkState(native, singleFrames.state);
    if (native.mode === "result") {
      assert.equal(step.result.medal, native.challengeMedal);
      assert.equal(step.result.metric, native.challengeResult);
      assert.equal(step.result.touch, native.deliveredTouched);
      assert.equal(step.result.note, native.challengeSummary);
      console.log(events[index], step.result.travel_frames, step.result.metric, step.result.medal);
      medals++;
      index++;
    }
  }
  assert.equal(index, events.length);
}
assert.equal(medals, 20);
assert.ok(sweeps > 0);
console.log({frames, medals, sweeps});
