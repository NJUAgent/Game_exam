# Integration check

## Restricted Oracle verification on WSL2

Branch suite 0.2.0. The selected 4 exams used native Harbor 0.31.0 with Docker Desktop and a separate network-disabled verifier. Resource enforcement was enabled. The Oracle used the public coding interface with no model host. Only the internal `sim` service was allowed during execution. Setup and grading had no egress.

Run from a clean checkout after preparing the dependencies described in the README. Use a new job name for each run.

```bash
python ci_checks/check-games.py
RCB_LIMITS_ENFORCE=1 harbor run --game-suite pyleste --standard -c configs/harbor/oracle.json --plugin game_harbor:GameRecords --jobs-dir jobs --job-name pyleste-local -y
```

Static checks passed for all 48 tasks in this branch. Common tests and the Harbor integration tests passed. Independent regrading used a second Harbor job with `source_jobs` set to `regrade` and the frozen task and environment configuration. We matched source trial IDs and compared reward and metrics files byte for byte. Each row below has a valid grade, a sealed monitor record without reported violations and a video with one initial frame plus one per accepted step. Scores are single reference runs. They do not estimate model performance.

| Exam | Seed | Steps | MP4 frames | Native return | Primary | End | Monitor samples |
|---|---:|---:|---:|---:|---:|---|---:|
| `pyleste-custom-spire-i01-standard` | 3 | 79 | 80 | 1 | 100 | native_terminated | 3 |
| `pyleste-custom-tower-i01-standard` | 2 | 147 | 148 | 1 | 100 | native_terminated | 4 |
| `pyleste-room-100m-i01-standard` | 0 | 67 | 68 | 1 | 100 | native_terminated | 4 |
| `pyleste-room-2100m-i01-standard` | 1 | 34 | 35 | 1 | 100 | native_terminated | 5 |

All four trials used the native cartridge update loop. The MP4 is the adapter audit rendering. The program controls individual frame inputs through the public client.

Both Harbor jobs reported four completed trials. An external queue script returned a shell parsing error after both jobs had finished. It had been edited while running. Neither Harbor job recorded a trial error.
