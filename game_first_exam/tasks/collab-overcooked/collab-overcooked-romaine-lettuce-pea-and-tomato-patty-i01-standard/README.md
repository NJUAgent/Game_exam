# collab-overcooked-romaine-lettuce-pea-and-tomato-patty-i01-standard

| | |
|---|---|
| Benchmark | Collab-Overcooked |
| Mode | standard (`game-standard/2.2`) |
| Twin | — (none: this exam uses the live benchmark interface) |
| Simulator / robot | `collab_overcooked` / `game-agent` |
| Family / instance | `level_6` / seed 0 |
| Oracle | `none` — No oracle is bundled. The two roles are controlled by separate agent sessions. |
| Agent time budget | 2540 s; tokens: protocol default (docs/protocol/running.md "Official runs") |
| Base image | `game-exam-collab-sim:d7ae1aa5e63d8ec076e96ee437fcbbd095278ef4-ebeba2950cce` |

## Task
Complete and deliver romaine lettuce pea and tomato patty.

## Difficulty
Original recipe romaine_lettuce_pea_and_tomato_patty from level_6.

## Reference solution
No reference policy is bundled. Each seat controls its own role.

## Verification
The on-time delivery deadline is joint step 97, inclusive. The verifier checks the sealed kitchen log and scores 70 × SR + 30 × PC. The raw score and any confirmed oven plating correction are reported separately.

## Resources
Caps per container (PROTOCOL §6).

| Container | CPUs | Memory | Processes | GPU memory | Disk |
|---|---|---|---|---|---|
| `main` (coordinator) | 1 | 1 GiB | 256 | no GPU | 2 GiB |
| `sim` | 2 | 2 GiB | 256 | no GPU | — |
| `chef` | 1 | 1 GiB | 128 | no GPU | — |
| `assistant` | 1 | 1 GiB | 128 | no GPU | — |
| `similarity` | 1 | 1 GiB | 128 | no GPU | — |
| verifier (as `main`) | 1 | 1 GiB | no cap | no GPU | 2 GiB |

- GPU: not needed.
