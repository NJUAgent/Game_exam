// SPDX-License-Identifier: GPL-3.0-or-later
import { createHash } from "node:crypto";
import { createInterface } from "node:readline";
import { newGame, observation, play } from "./native";

const game = newGame(JSON.parse(process.argv[2]));
function reply(accepted: boolean) {
    const { points, remaining_tiles, ...board } = observation(game);
    // Include the unseen queue, but do not serialize it to the agent.
    const hash = createHash("sha256").update(JSON.stringify({
        points, remaining_tiles, ...board, stack: game.tileStack.save(game.grid.atlas.shapes),
    })).digest("hex");
    process.stdout.write(JSON.stringify({points, remaining_tiles, ...board, accepted, hash}) + "\n");
}
reply(true);
for await (const action of createInterface({input: process.stdin, crlfDelay: Infinity})) {
    reply(play(game, action));
}
