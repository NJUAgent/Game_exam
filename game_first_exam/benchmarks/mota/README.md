# Magic Tower 50 · 50层魔塔

The [H5 game](https://h5mota.com/games/51/) runs in its own JavaScript replay checker, with seed 42 and the pure mode opening without extra HP. A fresh process starts on floor 1 for every task. There are no intermediate saves. The campaign ends on a native ending, death or budget exhaustion.

## Prepare release 5184

Both the native tests and the simulator use the six scripts from the H5 release with `main.version = 5184`. The public game URL now serves a different release even for requests with `?v=5184`. Four files changed in release 7988. Playing the reference inputs on both releases reached the same ending, but steps 1,282 and 1,283 showed 2,644 gold on 5184 and 2,734 gold on 7988. The map also differed.

Obtain an authorized snapshot of release 5184. Keep the original bytes and place these files together in one directory outside the checkout.

- `main.js`
- `libs.min.js`, `project.min.js`, `floors.min.js`
- `lz-string.min.js`, `priority-queue.min.js`

If you already have an authorized release 5184 simulator image in Docker, extract the files locally without starting the container. Set `OLD_SIM_IMAGE` to the image ID from that run.

```sh
export MOTA_PATH="$(mktemp -d)"
container="$(docker create --network none "${OLD_SIM_IMAGE:?Set OLD_SIM_IMAGE to a local 5184 simulator image}")"
docker cp "$container:/opt/mota/." "$MOTA_PATH/"
docker rm "$container"
```

Otherwise, set `MOTA_PATH` to the directory containing the six files. From the repository root, with Docker's containerd image store enabled, run the following commands.

```sh
python scripts/prepare_local_assets.py mota
docker build --no-cache -f game_first_exam/tests/envs/mota.Dockerfile -t game-tests:mota .
docker run --rm --network none -v "$PWD:/repo:ro" game-tests:mota bash game_first_exam/tests/run.sh mota
bash game_first_exam/tests/benchmarks/mota/verify_harbor.command
```

The preparation script checks each SHA-256 in [local-assets.json](local-assets.json), packages just those files and verifies the OCI digest before loading the local image. Repeat this step after clearing the Docker image store. Both Dockerfiles copy the same digest. The agent and verifier receive no scripts from this image. The runtime checks [sources.json](sources.json) before executing each game file. For direct use with Node.js 18 or later, keep `MOTA_PATH` set to the same directory.

A fresh clone alone cannot run the native game. The repository contains no game snapshot. Keep the assets, derived images and build cache private unless you have permission to share them.

## Continuous integration

`python game_first_exam/tests/benchmarks/mota/test_assets.py` checks the two build recipes, the runtime checksums and rejection of missing or corrupt files without requiring the game. The public workflow also runs the [offline scoring checks](../../tests/benchmarks/mota/test_scoring.py) and Harbor discovery. To run the native adapter, reference route and losing control in CI, an authorized runner needs access to a release 5184 snapshot. Set the repository variable `MOTA_5184_BASE_URL` to an HTTPS directory with those six filenames. Use a URL without credentials. CI verifies the snapshot before building. With the variable unset the job summary marks those checks as unrun.

## Runtime

The runtime uses no account, outbound requests, leaderboard submission, textures or audio.

The bridge uses the upstream initialization, movement, map triggers, combat, shopping, teleports, inventory and event queue. The browser shim advances virtual timers between decisions. Rendering and storage are inert. Choice events stop for input and resume through the original choice handler. The opening has two preselected menu answers. The help panel permits automation settings and return. Only the HP category is allowed at the end, so other rankings cannot replace the HP value. Recordings are symbolic views of the live state. The hero is @, enemies show tile numbers, D and K mark doors and keys, and UP and DN mark stairs.

Version 1.0.1 checks the same destination eligibility as the browser's floor selector before invoking the transporter. A trip to a forbidden or unvisited floor consumes one decision and leaves the hero in place. The native route checker can otherwise read missing stair coordinates, for example when asked to fly to floor 50 from a lower floor.

## Reference trajectory

The route uses play inputs from the [public 41,477 HP trace](https://github.com/luohuan02/mota-web-explorer/tree/407cc82b92061ce0b8cb0acfd232bab69fc1d04b/best) by luohuan02 (file ending in 纯净版TE-41477.h5route). It omits the two fixed opening replies and continues from floor 45 through the final return, encounter and HP choice. Each reference solution sends only public player commands. The game process and verifier receive no solution file. The reference values are evidence of feasibility. Scores do not depend on matching any route or final HP record.

## Standard evaluation

Score 0.8 × (highest floor reached − 1) / 49, plus 0.2 for finishing the true ending alive on floor 50 with the HP category. Returning to lower floors or losing preserves floor credit. Step rewards track increases in score. The simulator seals the action, reward and state fingerprint of each step together with the final hero, floor and ending fields. The isolated verifier requires the episode log, checks these fields and recalculates the score. This consistency check relies on the isolated simulator, without loading the game in the verifier. The [campaign](../../tasks/mota/README.md) starts at seed 42.

Run `bash game_first_exam/tests/benchmarks/mota/verify_harbor.command` to verify the reference route, zero control and recordings.
