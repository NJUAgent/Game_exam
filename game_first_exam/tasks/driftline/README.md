# Driftline

Both tasks support `coding` only. The agent writes and freezes an executable controller or an action list. Each standard task gives the agent 30 minutes of image-based practice followed by one fresh timed lap. Submit a control sequence or a JavaScript controller. The two tracks use the same car and a 100 Hz simulation.

| Task | Ordered checkpoints | Oracle time |
|---|---:|---:|
| [Crossover](driftline-crossover-i01-standard/README.md) | 4 | 53.29 s |
| [Showcase](driftline-showcase-i01-standard/README.md) | 7 | 82.25 s |

The leaderboard first compares the mean of the two valid progress fractions, then the lower total race time. An unfinished lap keeps its progress and counts 180 seconds. A missing submission scores zero progress and counts 180 seconds. Both trials must be valid. Identical results tie.

```sh
export GAME_NETWORK=restricted RCB_LIMITS_ENFORCE=1
efe run --game-suite driftline --standard --for-agent-type coding --list
efe run --game-suite driftline --standard --game-agent-type coding -c configs/harbor/oracle.json --plugin game_harbor:GameRecords --job-name driftline-oracle
python scripts/driftline_leaderboard.py jobs/driftline-oracle
```

The oracle is a validation control. For scored jobs, use one complete job per agent/model. See [the integration notes](../../benchmarks/driftline/README.md) for full ranking, provenance and offline 3D replay instructions.
