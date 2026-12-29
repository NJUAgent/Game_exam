# Black Box

Find the concealed balls by firing beams through the box, then mark and check a consistent placement. See the [native engine and packaging notes](../../benchmarks/rlp/README.md).

| Family | Board | Native parameters | Seed | Action budget | Oracle moves |
|---|---|---|---:|---:|---:|
| `compact` | 5×5 | `w5h5m3M3` | 92381604 | 64 | 4 |
| `classic` | 16×16 | `w16h16m10M16` | 34208917 | 320 | 15 |
| `variable` | 20×20 | `w20h20m13M22` | 79655381 | 420 | 20 |

Black Box 2.0.0 uses a 900-second wall-clock budget for each board.
The two larger boards have more probe ports and a wider set of possible
ball placements. Actions are coordinate macros on the native 512×512 board;
there is no reset or repeated-state cutoff. Both entries use coding agents.
The primary metric is `normalized_score = 100 × success` (0 or 100). The
verifier also retains `native_status` and `native_return`. The suite takes the
mean of family means (`family_macro`); report interactive and frozen results
separately. A filtered run is only a check of the selected families.

## Frozen-code evaluation

Use Harbor 0.31.0 and a new output directory outside the checkout. This
example uses the reference controller. Remove `--family compact` for all boards.

```bash
python game_first_exam/benchmarks/blackbox/frozen.py \
  --profile configs/harbor/oracle.json --family compact --parallel 1 \
  --output /tmp/blackbox-frozen-oracle
```

1. In each 900-second blind authoring session the agent has the public client
   and rules, but no simulator. Only the configured model endpoint may be
   added to its restricted network. The main collection hook kills remaining
   processes before `/app/output/` is collected. The offline submission verifier
   checks and hashes a nonempty regular `controller.py` (at most 1 MiB).
   `submission_valid` measures syntax acceptance only. Harbor-valid submissions
   at the authoring timeout remain eligible.
2. After network staging and normalization, the host installs the verified
   bytes and pins their SHA-256 in both instance copies. A fresh job checks
   the digest and runs the file as UID 65534 for at most 900 seconds, with only
   `sim` allowed. The normal independent verifier grades one live episode.
3. `frozen-report.json` links both jobs, their source and execution digests,
   and per-attempt outcomes. Each job has its own Harbor lock, GameRecords
   provenance, image IDs and monitor evidence. `--attempts N` means N separate
   authorings per board, averaged within family, never best-of-N. Missing or
   invalid submissions and unfinished games score zero. Missing trials and
   infrastructure faults make the complete macro unavailable.

For a real model the optional `configs/harbor/codex-deepseek-high.json`
profile reads `OPENAI_API_KEY` as a DeepSeek API key.

## Historical calibration (1.3.0 only)

Before the Harbor, scoring and instruction migration, four attempts per
board with Codex 0.167.1 and `deepseek-flash` at high
reasoning effort produced these outcomes.

| Board | Solved | No valid submission | Execution timeout | Program exited unsolved |
|---|---:|---:|---:|---:|
| 5×5 | 2 | 2 | 0 | 0 |
| 16×16 | 0 | 2 | 1 | 1 |
| 20×20 | 0 | 2 | 0 | 2 |

All 12 authoring sessions reached the deadline. The isolated verifier accepted
six submissions and Harbor then executed them. The two 5×5 wins took 24 and
19 actions. On 20×20, two programs probed all 80 ports before exiting without a
solution.

## Interactive and reference runs

```bash
harbor run --game-suite blackbox --standard --list
harbor run --game-suite blackbox --standard -c configs/harbor/oracle.json --plugin game_harbor:GameRecords
```
