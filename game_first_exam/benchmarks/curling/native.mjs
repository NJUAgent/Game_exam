// User-provided upstream modules are imported read-only, without patching them.
import {pathToFileURL} from "node:url";
import path from "node:path";

const root = process.env.RCB_CURLING_SRC || "/opt/game";
const upstream = name => import(pathToFileURL(path.join(root, "src", name + ".js")).href);
const game = await upstream("game/state");
const {simulateTrajectory} = await upstream("physics/trajectory");
const {SHEET} = await upstream("physics/constants");
export const {CHALLENGES} = await upstream("game/challenges");

function position(s) {
  return {x: s.x, y: s.y, team: s.team, removed: s.removed || !s.inPlay};
}

export function run(id, command = null) {
  const event = CHALLENGES.find(c => c.id === id);
  if (!event) throw Error("Missing challenge");
  const state = game.createGameState();
  game.seedChallenge(state, id);
  if (!command) {
    return {
      id, target: {x: event.target.x, y: event.target.y},
      thresholds: event.thresholds, event: event.shotType, stones: state.stones.map(position),
      tee: SHEET.TEE_Y, hog: SHEET.HOG_LINE_Y, house: SHEET.HOUSE_RADIUS,
      back: SHEET.BACK_LINE_Y, preset: state.weightPresets[state.selectedWeight].velocity,
    };
  }
  const [aim, power, spin] = command;
  game.setAim(state, aim / 1000);
  game.setPowerCharge(state, power / 10000);
  game.setSpin(state, spin);
  const released = game.releaseShot(state, 0);
  if (!released) throw Error("Release failed");
  const others = state.stones.filter(stone => stone !== released);
  const result = simulateTrajectory(released, others);
  state.stones = result.stones;
  state.deliveredTouched = result.deliveredTouched;
  game.finalizeTravel(state, result.elapsedTime * 1000);
  if (!Number.isFinite(state.challengeResult)) throw Error("Missing result");
  return {
    metric: state.challengeResult, medal: state.challengeMedal, note: state.challengeSummary,
    stones: state.stones.map(position), touch: result.deliveredTouched, hogged: result.hogged,
    path: result.trajectory.filter((_, i) => i % 18 === 0).map(p => [p.x,p.y]),
  };
}
