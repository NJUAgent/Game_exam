# balatro-ion-i01-standard

| | |
|---|---|
| Benchmark | Balatro |
| Mode | standard (`game-standard/2.2`) |
| Twin | — (none: Balatro has no privileged mode, PROTOCOL §2) |
| Simulator / robot | `balatro` / `game-agent` |
| Family / instance | `ion` / seed 2032 |
| Oracle | `full` |
| Agent time budget | 600 s; tokens: protocol default (docs/protocol/running.md "Official runs") |
| Base image | `docker.io/library/python:3.12.10-slim-bookworm@sha256:fd95fa221297a88e1cf49c55ec1828edd7c5a428187e67b5d1805692d11588db` |

## Task
Play one Plasma Deck run on Black Stake. Earn increasing credit across 24 blinds. Clear the Ante 8 boss for full credit.

## Difficulty
Up to 480 decisions. The Plasma Deck balances chips and multiplier before scoring and doubles base blind targets. Small blinds pay no base reward. Targets rise faster than on White Stake. Eternal Jokers can appear and cannot be sold or destroyed.

Play a continuous Plasma Deck run on Black Stake. Each ante has a small blind, a big blind and a boss blind. Every blind must be played, with the same run and inventory carried forward. The opening small blind is selected for you. Each blind has its own chip target. Read the current boss effect before planning. A failed blind ends the run.

The observation includes state, zero-based hand positions, card effects, money, jokers, consumables, hand levels, blinds, target, round resources and the current shop or pack when open. See actions for available verbs. Use play I J ... or discard I J ... for one to five distinct hand indices. At ROUND_EVAL use cash_out. In SHOP use buy card I, buy pack I, buy voucher I, sell joker I, sell consumable I, reroll or next_round. Use select at BLIND_SELECT. In an opened pack use pack I or pack skip. Use use I for consumable I. For targeted consumables or pack cards append the target hand indices. Invalid choices consume a decision. There is no reset. You win immediately after clearing the last required boss. The 24-blind run also requires the native win flag.

After n cleared blinds your score is (2 ** (n / 6) - 1) / 15. Each successive blind is worth more. A given blind type pays twice as much two antes later. For example, 12, 21, 23 and 24 clears earn about 20%, 68.76%, 88.36% and 100%. A loss, time limit or decision limit keeps earned credit. Skipping a blind is unavailable.

## Reference solution
The oracle uses the public client. The isolated verifier checks the result against native metrics.

## Verification
See `tests/grade.py`.

## Resources
Caps per container (PROTOCOL §6).

| Container | CPUs | Memory | Processes | GPU memory | Disk |
|---|---|---|---|---|---|
| `main` (the agent's) | 1 | 1 GiB | 256 | no GPU | 2 GiB |
| `sim` | 1 | 1 GiB | 128 | no GPU | — |
| verifier (as `main`) | 1 | 1 GiB | no cap | no GPU | 2 GiB |

- GPU: not needed.
