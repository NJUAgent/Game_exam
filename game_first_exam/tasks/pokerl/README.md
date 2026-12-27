# PokeRL

The simulation calls [PokemonRL](https://github.com/reddheeraj/PokemonRL/tree/7a6710d2cc1214e6cd606a9fc984ce789de32d2e) at commit `7a6710d2cc1214e6cd606a9fc984ce789de32d2e` with PyBoy 2.6.1 and the unmodified `PokemonRedEnv` and `PokemonRedWrapper`. See [locked dependencies](../../benchmarks/pokerl/requirements.txt).

## Interface and scoring

All five single-player tasks declare `coding`. The public GameClient accepts one of seven button names and delivers the native frame stack to the control program. There is no interactive desktop and no bound direct model interface. Each call advances exactly one upstream step. Waiting consumes session time without advancing emulation. The main and monitor containers wait for simulator readiness. Under Harbor's default restricted policy, Oracle reaches only `sim`, which has no external route. The monitor and separate verifier run offline.

Each objective is worth 100 points for full completion and 0 otherwise. An objective reached on the last permitted step counts. The `family_macro` reducer averages the five family scores with equal weight. Equal scores tie. The raw training return sums unmodified incremental rewards and is reported independently. An exam may succeed despite a negative training return. These are custom exam objectives, not a leaderboard of native RL training returns.

| Exam | Save and requirement | Exam step cap | Session | Reference steps | Native return | End reason |
|---|---|---:|---:|---:|---:|---|
| House Exit | Bedroom, reach the outdoor map | 200 | 600 s | 70 | 55.300000 | native_terminated |
| Rival Battle | Lab battle, win with first party member alive | 1000 | 600 s | 810 | 241.800000 | policy_stop |
| Story Run | Bedroom, go outside, visit lab, take a starter and win the rival battle | 3000 | 600 s | 2021 | −5732.030228 | policy_stop |
| Starter Sweep | Three such stories from the bedroom with each species once | 9000 | 1800 s | 6544 | −18845.950685 | policy_stop |
| Reach Viridian | Pallet Town after rival victory, cross Route 1 and reach Viridian with a living party | 1500 | 600 s | 659 | 331.997468 | policy_stop |

The sweep reloads the same save after each of the first two runs, ending each run on its first rival result or after 3000 accepted steps. The verifier checks completed runs, their step counts, the starter mask and last-run objective evidence. There is no manual reset. A blackout ends the route. Native ending and truncation flags come from the emulator wrapper. Exam-specific objectives use the shared `policy_stop` mechanism and public action exhaustion uses `step_limit`. The upstream training caps per run are 2000 (house), 3000 (battle) and 5000 (default).

## Native comparison and version boundary

Version 0.4.0 restores the original action timing. Directions issue two one-tick presses separated by a released tick. A or B uses one press tick. The native skip adds four ticks, giving 7, 5 and 4 ticks for a direction, A/B and no-op respectively. The former adapter substituted 31 ticks for every non-idle action. All five previous reference sequences diverged when replayed through the real button handler. They have been replaced. The 500-step battle reference still had an active battle after 500 stock A presses. The new winning sequence took 810 steps, so only this exam changed its cap, to 1000. This measurement does not prove that a shorter win is impossible.

Version 0.4.0 also restores the exact four consecutive grayscale screen and exploration-mask pairs in the upstream `(72, 80, 8)` uint8 array. The new observation profile is `pokerl-screen-mask-stack-v1`. Each response additionally carries the latest grayscale screen as a PNG. The audit recording uses that latest frame duplicated across RGB. The reference client sees no privileged game-memory values. Do not aggregate these exams with previous screen-only or long-press results.

The figures in the table are from a direct offline calibration using the frozen save states. [Reproduction test](../../tests/native_pokerl.py) accepts a local cartridge path in the pinned simulator dependencies with the repository mounted read-only. It creates a second unmodified wrapper and feeds it the same button names. All five initial fingerprints, frame stacks, public compressed bytes, native info, incremental rewards and native terminal/truncation flags matched per step. Two sweep resets occurred at cumulative steps 2272 and 4293, then the third victory at 6544. The shipped programs consume only public observations and step numbers and replay fixed inputs. These checks are separate from Harbor job and regrade results.

## Required ROM and bundled save states

Use a legally obtained English USA/EU SGB Enhanced cartridge dump (1,048,576 bytes, SHA-256 `5ca7ba01642a3b27b0cc0b5349b52792795b62d3ed977e98a09390659af96b7b`). On a Docker host with a containerd image store, run

```bash
python scripts/prepare_pokerl_rom.py /path/to/PokemonRed.gb
```

This checks the dump and loads a reproducible, digest-pinned local OCI layer. No network is needed for this command. Keep ROMs outside the repository and do not publish the layer or derived sim images. The Dockerfiles copy the ROM only into the simulation at the path pinned by each instance. The verifier and main containers receive no ROM. The tracked PyBoy save states use sequence1 for the bedroom, sequence3 for the rival battle and sequence4 for the route.

## Reproduce

After preparing the ROM, run these commands with Harbor 0.31.0 from the repository root.

```bash
export RCB_LIMITS_ENFORCE=1
harbor run --game-suite pokerl --standard -c configs/harbor/oracle.json --plugin game_harbor:GameRecords --jobs-dir jobs --job-name pokerl-native -y
```

The demo contact sheets predate version 0.4.0 and are retained for historical reference only.

[Isolated Harbor run and regrade results](VALIDATION.md)
