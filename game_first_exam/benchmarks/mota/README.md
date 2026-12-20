# Magic Tower 50 · 50层魔塔

The [H5 game](https://h5mota.com/games/51/) runs in its own JavaScript replay checker, with seed 42 and the pure mode opening without extra HP. A fresh process starts on floor 1 for every task. There are no intermediate saves. The campaign ends on a native ending, death or budget exhaustion.

## Runtime and source

The original game and its art are external. Docker BuildKit needs access to h5mota.com at build time. Its six script downloads are checksum pinned in the Dockerfiles and checked again against [sources.json](sources.json) at startup. A changed release requires review and new fingerprints. For direct local use, put the six matching files under their base names in a directory specified by MOTA_PATH and use Node.js 18 or later. The runtime uses no account, outbound requests, leaderboard submission, textures or audio. Do not redistribute the upstream game or a built simulator image without permission.

The bridge uses the upstream initialization, movement, map triggers, combat, shopping, teleports, inventory and event queue. The browser shim advances virtual timers between decisions. Rendering and storage are inert. Choice events stop for input and resume through the original choice handler. The opening has two preselected menu answers. The help panel permits automation settings and return. Only the HP category is allowed at the end, so other rankings cannot replace the HP value. Recordings are symbolic views of the live state. The hero is @, enemies show tile numbers, D and K mark doors and keys, and UP and DN mark stairs.

Version 1.0.1 checks the same destination eligibility as the browser's floor selector before invoking the transporter. A trip to a forbidden or unvisited floor consumes one decision and leaves the hero in place. The native route checker can otherwise read missing stair coordinates, for example when asked to fly to floor 50 from a lower floor.

## Reference trajectory

The route uses play inputs from the [public 41,477 HP trace](https://github.com/luohuan02/mota-web-explorer/tree/407cc82b92061ce0b8cb0acfd232bab69fc1d04b/best) by luohuan02 (file ending in 纯净版TE-41477.h5route). It omits the two fixed opening replies and continues from floor 45 through the final return, encounter and HP choice. Each reference solution sends only public player commands. The game process and verifier receive no solution file. The reference values are evidence of feasibility. Scores do not depend on matching any route or final HP record.

## Standard evaluation

Score 0.8 × (highest floor reached − 1) / 49, plus 0.2 for finishing the true ending alive on floor 50 with the HP category. Returning to lower floors or losing preserves floor credit. Step rewards track increases in score. The [campaign](../../tasks/mota/README.md) starts at seed 42.

Run `bash game_first_exam/tests/benchmarks/mota/verify_harbor.command` to verify the reference route, zero control and recordings.
