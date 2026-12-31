# catan-sdk-program-i01-standard

| | |
|---|---|
| Benchmark | Catan SDK |
| Mode | standard (`game-standard/2.2`) |
| Twin | — (none: Catan SDK has no privileged mode, PROTOCOL §2) |
| Simulator / robot | `catan_sdk` / `game-agent` |
| Family / instance | `program` / seed 30000 |
| Oracle | `partial` — The sample is a protocol probe, not a winning policy. |
| Agent time budget | 1800 s; tokens: protocol default (docs/protocol/running.md "Official runs") |
| Base image | `game-exam-catan:ee0632d7d03847f0f652c5723fba12b03115906e` |

## Task
Submit one Python controller for 80 four-player Catan games.

## Difficulty
All four opponent mixes use the same eight fixed boards. CityBot plays in every game. The controller plays all four seats against CCC on every board and two seats per mixed group per board, for 20 games per seat overall.

## Reference solution
The sample exercises the public interface. It does not guarantee a win.

## Verification
The verifier checks the program digest, the 80 scheduled seats and all completed SDK game logs. Wins earn 100 and other completed games earn up to 25. Invalid callbacks earn zero. The group means contribute 40% for CCC and 20% each for CCD, CCH and DDC. This equals the mean of all 80 scores. Success requires 80 wins.

## Resources
Caps per container (PROTOCOL §6).

| Container | CPUs | Memory | Processes | GPU memory | Disk |
|---|---|---|---|---|---|
| `main` (the agent's) | 2 | 4 GiB | 256 | no GPU | 2 GiB |
| `worker` | 1 | 2 GiB | 64 | no GPU | — |
| `sim` | 2 | 4 GiB | 256 | no GPU | — |
| verifier (as `main`) | 2 | 4 GiB | no cap | no GPU | 2 GiB |

- GPU: not needed.
