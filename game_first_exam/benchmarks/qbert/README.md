# Q*bert

The player hops diagonally on a pyramid to recolor cubes while avoiding enemies
and falls. The six actions come from `ALE/Qbert-v5`. ALE rewards cube changes,
board clears and certain encounters.

| Task | Playable opening | Seed | Difficulty switch | New points |
|---|---|---:|---:|---:|
| `pyramid` | Start of the original game | 11 | 0 | 7,000 |
| `board-clear` | Active board after the first clear, with enemies already moving | 13 | 0 | 4,000 |
| `expert-hops` | Later board with a different color palette and partially changed cubes | 17 | 1 | 3,800 |

All starts use mode 0. The tasks test planning from progressively later
positions. Native rewards earned during play count toward the target. Each
task uses the 20-minute, best-of-three evaluation with up to 3,000 actions per
attempt.

The oracles replay native action sequences generated from the upstream Stable-Baselines3
[PPO checkpoint](https://huggingface.co/sb3/ppo-QbertNoFrameskip-v4/tree/435f07da1417da104442bdd8685ecc2a86aea648).

[Shared ALE settings and execution](../ale/README.md)
