// Private evaluator process. Only native actions cross stdin, never paths or JS.
import { createInterface } from "node:readline";
import { BenchmarkGameRuntime } from "/opt/mazebench/benchmarking/v1/runtime.mjs";
import { createRunIntegrity } from "/opt/mazebench/benchmarking/v1/integrity.mjs";

const [directory, startRoom] = process.argv.slice(2);
const root = "/opt/mazebench";
// Only explicit null is unlimited. Omitting actionLimit selects a short fallback.
const options = { startRoom, actionLimit: null, incremental: true };
await createRunIntegrity(root, directory, options);
const game = await BenchmarkGameRuntime.create(root, directory, options);

function send(obs, error = null) {
  if (obs.action_limit !== null || obs.actions_remaining !== null) {
    throw new Error("MazeBench unexpectedly enabled an action limit");
  }
  // Never forward record paths, state hashes or engine internals to the agent.
  const { room, level, player, camera, game_status, action_count, gems_collected,
    gems_total, gems_remaining_in_room, visited_rooms, rooms_visited, novel_state } = obs;
  const last = obs.recent_actions.at(-1);
  const observation = { room, level, player, camera, game_status, action_count,
    gems_collected, gems_total, gems_remaining_in_room, visited_rooms, rooms_visited,
    novel_state, error, last: last ? {
      action: last.action, moved: last.moved, blocked: last.blocked, died: last.died,
      roomBefore: last.roomBefore, roomAfter: last.roomAfter
    } : null };
  console.log(JSON.stringify({ observation, hash: obs.state_hash }));
}

let current = await game.renderObservation();
send(current);
for await (const action of createInterface({ input: process.stdin })) {
  if (current.game_status === "dead" && ["up", "down", "left", "right"].includes(action)) {
    send(current, "No active player. Undo, reset or enter a visited room.");
    continue;
  }
  try {
    current = (await game.apply(action)).observation;
    send(current);
  } catch (error) {
    // Native room rejects happen before any change. Storage/physics errors are fatal.
    if (!/^Room [A-P]x[A-P] (has not been visited|has no authored player start)\.$/.test(error.message)) {
      throw error;
    }
    send(current, error.message);
  }
}
