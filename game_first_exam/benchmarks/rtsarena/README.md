# RTS Arena · Duel Ladder Program v1

This benchmark evaluates one autonomous controller per coding trial. The standard suite runs Solo. The optional contest command uses the same accepted submissions for a two-program tournament. One development budget covers all maps. The developer does not interact with the official games.

## Source and scope

[RTS Arena](https://github.com/Nipale-ai/rts-arena/tree/2f496923664e2127f398747c60b80b804a30889a) by Niklas Lenz, MIT. See native/LICENSE and native/CREDITS.md. The native subtree contains the upstream simulation, scripted bots, validation, scenario and replay dependencies. The only local change there is a terminal-batch check in native/tools/solo/judge.mjs. The scenario is scenarios/duel-ladder.json. The current simulator content ID is sim-5b029590482b. Native snapshots resolve to this exact version. The files-only manifest pins source bytes. The Oracle bundles the same upstream boom script with chat off and no tuning overrides. The developer receives kit/game_client.py, kit/manual.md, the command schemas, the fast catalog and the shared connection helper. The image copies only the public kit from this benchmark.

Node 24.22.2, Python 3.12, QuickJS 1.19.4, Linux amd64. Use Harbor 0.31.0 and Docker Compose. The service uses one Node engine per game. Each submitted seat runs in its own Python process with a memory-limited QuickJS VM, CPU interrupts and a pipe watchdog. No host callbacks or model calls are exposed. QuickJS provides language isolation inside the task container. Its OS isolation has not been independently audited. Use trusted, locally collected Harbor artifacts as input to the contest utility. A SHA-256 digest checks consistency and does not authenticate an arbitrary externally supplied record.

## Agent interface

The only task, `rts-arena-duel-i01-standard`, declares `coding`. The participant writes and submits a JavaScript module through the Python client. Each callback receives structured fog-of-war observations and command feedback, and returns at most 24 executed orders. There is no direct text decision loop, image feed, GUI or live spectator for the agent. The 3D spectator is generated after play. Pairing consumes two independent submissions to this same task.

The registered contract uses the standard schema checks, instruction routing, restricted networking, collection hook and game reports. A separate practice service keeps the ten public seeds, request accounting and last accepted module outside the developer workspace. A generic workspace file collection alone would also accept edits made after the last explicit submission. The clock plugin uses native agent phase events. The collection hook requests `entry.json` when sealing. Only the offline verifier produces `final.json` and the official games. At the source the agent can reach only `sim`, setup and verification are offline. The restricted launcher provisions isolated bridges and any separately configured model endpoint.

## Execution

From repository root, use a Docker image store capable of resolving local files-only content by digest. The suite launcher adds program_clock:ProgramClock. It records Harbor agent start and end on the sim service and requires a local Docker backend. A missing clock is an infrastructure error. The repository launcher also loads that plugin for a restricted prepared game config. Use the repository entry point for both paths.

~~~bash
python scripts/prepare_games.py --suite rts-arena --validate-only
harbor run --game-suite rts-arena --standard --for-agent-type coding --list
harbor run --game-suite rts-arena --standard --game-agent-type coding -c configs/harbor/oracle.json --plugin game_harbor:GameRecords
harbor run --game-suite rts-arena --standard --game-agent-type coding -c configs/harbor/nop.json --plugin game_harbor:GameRecords
docker build -f game_first_exam/tests/envs/rtsarena.Dockerfile -t game-tests:rtsarena .
docker run --network none --rm -v "$PWD:/repo:ro" game-tests:rtsarena bash game_first_exam/tests/run.sh rtsarena
~~~

Use two independently completed trial directories containing `result.json` and `artifacts/data/entry.json` as A and B. Keep each parent job and the prepared task referenced by its native lock. The contest utility checks each native lock independently and compares the original exam digest, frozen instance and delivered instruction. Agent-specific routing metadata can give the two prepared copies different checksums. Each contest requires a new output directory. A missing entry stays unranked in Solo and cannot be paired. Forfeits during a match count under the rules below.

~~~bash
python scripts/rts_contest.py solo "$A" "$B"
python scripts/rts_contest.py pair "$A" "$B" --out "$OUT"
~~~

The pair command starts a read-only offline Docker container with separate read-only source and input mounts. It accepts a locally built test image through --image. An operator should keep evaluation outputs private until both submissions are frozen. Pairing never re-runs the coding agent. Real models, multi-agent API scheduling and external publication are outside these commands.

## Frozen rules

- Ten tune seeds, 1800 development seconds, 450000 practice ticks, one accepted file at a time. The last explicit submit before collection wins. Only the sim's sealed bytes are consumed. No submission scores zero and is listed unranked. A program fault costs the game. Missing or invalid replay evidence blocks ranking.
- Fast on 96 × 96, no bot chat, shrines, wonder or sudden death. The native engine steps at ten logical ticks per second up to 15000 ticks. Each controller sees observe with fullIds and a previous-window event cursor. Both starting locations are public. The submitted program has only the visible JSON and bounded per-command feedback. Unknown object IDs and malformed commands are rejected before dispatch.
- The controller returns up to 24 orders every 20 ticks. There is no wall-clock pacing, LLM tool retry or automatic purchase. This changes latency and decision frequency relative to live LLM runs. Scores belong to the program protocol. Solo follows the opponent-first order of LiveMatch. Paired play uses the shared pre-action state and seeded firstPlayer order from tools/run-match.mjs.
- Solo runs two board seeds on both sides against idle and the eight board seeds in order against rush, boom, turtle and towers, alternating the contestant seat within each style. The board seeds are public upstream. Destruction including stranded is the only Solo win. The score is (L0 wins + L3 wins) / 12, equivalent to weights 1/3 and 2/3 on tier win rates. Equal scores share a rank. The success field records completion of all twelve without program faults. The ranking uses weighted_win_rate.
- Paired play repeats each of the eight board maps with seats reversed. Compare win counts, preserving ties. Cutoff and mutual destruction are draws. Resignation or a single program fault gives the opponent a win. Simultaneous faults award neither side a win. Neither game count nor opponent can be selected by the submission.
- Each normal match requires native replay verification of checkpoints and final hash. Per-game logs, final states, offline 3D replays and hashes live under verifier/solo or paired. Technical failures have a diagnostic prefix only. Trusted recordings are never returned to the developer.

## Offline 3D replays

Each game automatically produces a standalone `replay.html`. Open it in a WebGL 2 browser. The original spectator uses the classic procedural 3D models. Drag to pan, right-drag to orbit and scroll to zoom. Press C for the director, Space for pause, H for the HUD, F for P1 fog and R to restart playback. Speed controls go up to 32×. Full vision is for review only. The HUD shows in-game statistics. Use `event.json` for tournament scoring.

The verifier writes the frozen viewer plus an escaped JSON record of the map configuration, commands and hashes. It never runs a browser. The viewer simulates the match locally and checks the checkpoints and terminal hash. Controller source and model calls are not part of playback. Do not release these artifacts to contestants before submissions close. Keep HTML downloads separate from authenticated web origins.

`viewer.html` is built from the pinned MIT upstream spectator and Three.js r170. It includes both license notices. The offline adapter replaces the live event stream and controls, drops lobby, audio and intervention tools, and selects the native width/depth camera path for spectator overview shots. Rebuild from the benchmark directory using `python replay/build.py /path/to/rts-arena /path/to/esbuild` with esbuild 0.28.2. The upstream clone must contain the pinned commit. Both the game files and the viewer are checked into the files-only image. Only the verifier receives the viewer. Refresh the image and task digests after rebuilding.

## Differential replay

Use a clean upstream checkout at the pinned commit and a completed game directory. The optional check consumes only the recorded commands. It compares the initial state, every tick, observations from both seats, command feedback, score checkpoints, terminal result and Solo judge for destruction and cutoff games. See [validation](VALIDATION.md) for the audit scope and the separate resignation tests.

~~~bash
node game_first_exam/tests/rtsarena_parity.mjs "$UPSTREAM" "$A/verifier/solo/game-01" "$OUT/paired/game-05"
~~~

## Maintenance

Use the native tests for seed 489649 and both fixed command histories when changing the bridge. A new simulator, rules, observation or schedule needs a new version. Keep kit/tools.json parameter schemas aligned with TOOLS. Retain local descriptions for gather, attack_wave, note, say and unavailable actions. Regenerate kit/catalog.json from catalog with resolved duel rules. To rebuild the example controller, bundle solution/entry.js via stdin in the benchmark directory with esbuild 0.28.2, --bundle --target=es2020 --define:process.env.TUNE=undefined --format=iife --minify. Rename globalThis.decide to globalThis.botThink and append the exported decide wrapper from solution/controller.js. The example is an integration control, not a guarantee of a perfect score.


## Verification boundaries

The trial uses the program submission path. Practice and official matches share the native engine and decision cadence. Practice exposes only sampled seat views, limited feedback and a native winner. A mutual elimination can have a native tiebreak winner even though it earns no Solo point. The separate verifier classifies the outcome by replay. The two controllers receive no opponent chat on this fixed callback schedule. Both use the same offline manual. The briefing version is part of the frozen instance so earlier pilot submissions cannot enter a new contest.

Upstream ReplaySim stops on reaching the result tick. A resignation can end the game inside a command, without advancing that tick. In this case the judge first checks the regular pre-command checkpoints and applies the remaining terminal commands in order. This path requires an accepted resignation, a finished game and the original final hash and winner. Only a resignation can have a zero-tick nontechnical result. The renderer keeps the terminal frame even at tick zero. No simulation source or score weight changes.

Run the native tests to check the published exercise, partial queues, command feedback, seat visibility, resignation on and between checkpoints, and outcome aggregation. For an offline image check, run the task's built main image with Docker networking disabled and inspect /app/manual.md. Confirm that /app contains no scenario, replay code, scripts for opponents or solution.
