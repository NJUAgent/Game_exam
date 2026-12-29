# Seaquest

The player pilots a submarine, fires at enemies, collects divers and surfaces
before oxygen runs out. `ALE/Seaquest-v5` supplies 18 joystick/button
combinations, including moving and firing together.

| Task | Playable opening | Seed | Difficulty switch | New points |
|---|---|---:|---:|---:|
| `patrol` | Normal start at the surface | 11 | 0 | 1,500 |
| `rescue` | Submerged with one diver and 14/64 oxygen | 13 | 0 | 1,200 |
| `expert-dive` | Later dive with one diver and 6/64 oxygen | 17 | 1 | 1,100 |

All starts use mode 0. In `rescue` and `expert-dive`, fill the oxygen gauge at
the surface before losing the first submarine. The simulator exposes the
latched `refill_completed` flag and the verifier assigns a zero score until
the flag is true. All points earned during play count after this requirement
is met. In `patrol` the flag is always false and does not affect scoring.
Surfacing after a dive with no divers costs a life. A full refill is
distinct from delivering a group of six divers. The two gated tasks check
depth (RAM 97 ≤ 17) and full oxygen (RAM 102 = 64) after each action.
Each task uses the 20-minute, best-of-three evaluation with up to 3,000 actions
per attempt. The refill condition is checked separately in each episode.

The frozen oracles replay native action sequences generated from the
upstream Stable-Baselines3
[DQN checkpoint](https://huggingface.co/sb3/dqn-SeaquestNoFrameskip-v4/tree/4173d060950e4b637c69cbce3cbe8d88285ab028).

[Shared ALE settings and execution](../ale/README.md)
