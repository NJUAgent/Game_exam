# stardojo-crafting-12-cook-1-fried-egg-with-stove-standard

| | |
|---|---|
| Benchmark | StarDojo-Lite |
| Mode | standard (`game-standard/2.2`) |
| Twin | — (none: this suite uses an isolated game service) |
| Simulator / robot | `stardojo` / `game-agent` |
| Family / instance | `crafting` / seed 0 |
| Oracle | `none` — No reference trace is bundled for this Lite task. |
| Agent time budget | 900 s; tokens: protocol default (docs/protocol/running.md "Official runs") |
| Base image | `docker.io/library/python:3.12.10-slim-bookworm@sha256:97983fa8cc88343512862c62307159a82261c3528dc025f79e5a3f7af43e50b4` |

## Task
Use the kitchen stove to cook 1 Fried Egg and collect it in your inventory.

## Difficulty
Upstream difficulty is easy, with a limit of 30 accepted actions.

## Reference solution
This task has no bundled reference trace.

## Verification
The separate verifier awards 1 for native completion and 0 for a valid unfinished episode. See the [suite scoring rules](../README.md#scoring-and-limits).

## Resources
Caps per container (PROTOCOL §6).

| Container | CPUs | Memory | Processes | GPU memory | Disk |
|---|---|---|---|---|---|
| `main` (the agent's) | 2 | 2 GiB | 256 | no GPU | 3 GiB |
| `sim` | 3 | 3 GiB | 256 | no GPU | — |
| verifier (as `main`) | 2 | 2 GiB | no cap | no GPU | 3 GiB |

- GPU: not needed.

## Details
| | |
|---|---|
| Agent type | `coding` |
