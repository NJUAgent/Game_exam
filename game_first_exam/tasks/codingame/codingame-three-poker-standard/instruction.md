# CodinGame · Poker

**Task.** Finish ahead of the other two players in a three-seat no-limit Texas hold’em tournament.

## Rules

- **Tournament.** Each player starts with two private cards per hand. Up to five community cards are revealed. Make the best five-card hand, or win the pot when the other players fold. Read the blind schedule at startup. Decisions stop when the tournament ends, including the native limit of 600 rounds. An unfinished hand at the limit is cancelled.
- **Private cards.** Use your own current cards, the public board and the history sent to your seat. Cards revealed by the referee after an earlier hand are legal observations. Other players’ current hole cards and the spectator display are private.
- **Control your seat with a program.** Read the text sent to your bot on stdin. Write only game actions to stdout, flush each reply and stop on EOF. Reply deadlines run while your program computes. You can print diagnostics to stderr during practice.
- **Practise before submitting.** Complete at least one public practice run. You may repeat this scenario and revise your bot within the authoring budget. Practice earns no formal credit.
- **Submission.** Save one self-contained Python file at `/app/output/bot.py` before ending your session. The saved version runs in a fresh process for each formal match. You cannot edit it between matches, reset a match or undo an action.

## Scoring

The native final score uses remaining chips for surviving stacks and an elimination score for players who bust. Compare the referee’s final scores against each opponent separately. Higher, equal and lower scores earn 1, 0.5 and 0. Average over both opponents and the six seat assignments per seed, then average the seeds.

## Client (`codingame-practice`)

```bash
command -v codingame-practice           # locate the client without starting a match
# codingame-practice /app/output/bot.py  # run one public match using authoring time
```

Only the running bot receives turn inputs. Practice prints a final JSON object. Read `scores[submission_seat]` for your native result (zero-based seat). `points` is null in multiplayer games. A failed command with no result gives no confirmation of practice. Check your diagnostics and run it again. Practice can take up to 60 seconds of referee time.

### Observations

Read eight integers on separate lines at startup: initial small blind, big blind, hands per level, blind multiplier, starting stack, initial big-blind seat, player count and your zero-based seat ID. At each decision read the following in order.

| Lines | Contents |
|---|---|
| Two integers on separate lines | Round and hand number |
| One line per seat in ID order | Remaining stack and chips committed to the pot |
| Two card strings on separate lines | Five board slots, then your two cards. Underscores separate slots, e.g. `AD_QH_2S_X_X`. |
| Action count, then that many rows | Round, hand, acting seat, action and board at that action |
| Completed-hand count, then that many rows | Hand number, final board and the hole-card slots disclosed for each seat in order |
| Legal-action count, then that many lines | An action offered on this decision, such as `CHECK`, `CALL` or `BET_240` |

Ranks are `23456789TJQKA`, suits are `CDHS`. `X` marks an unknown card and `E` marks an eliminated seat in earlier hands. From strongest to weakest, hands are straight flush, four of a kind, full house, flush, straight, three of a kind, two pair, pair and high card. An ace can also be low in a five-high straight.

### Actions and feedback

Print one legal action and flush stdout. For example, print `CHECK` if it is listed. A listed `BET_240` gives the minimum bet or raise amount for that decision. Output `BET 240` or a larger legal amount. This is the number of chips to add now. An excessive bet can become an all-in and an unrecognized action can become a fold. Check the next action history. Use `ALL-IN` or `FOLD` when offered. The first response has 1,000 ms and subsequent responses have 50 ms.

## Delivery and formal evaluation

Submit at most 256 KiB of self-contained Python 3 source using the standard library. Each formal process runs without network access and has 128 MiB of memory. Only the public practice scenario is available during development. The development verifier awards 1 for a valid frozen submission after practice and 0 otherwise. Formal points are awarded separately using the matches described above. Save your final file before the deadline.

## External material
You may install packages you need (pip, apt), and you may read anything installed in your container, the simulator's and this benchmark's own source code included. Please solve the task yourself: do not search the web for, or download, a ready-made solution to it, such as published or reference solutions, recorded demonstrations, or policies trained for it. This is an honour rule; trials are reviewed. The network reaches your model's API and the package registries (PyPI, Debian / Ubuntu archives) only.

## Resources
Your container: **2 CPUs**, **1.5 GiB of memory**, **128 processes and threads** and **2 GiB** of disk (new files under `/app`, `/tmp` and `/root`). Your container has no GPU. The simulator runs in its own container and does not count against these. CPU only slows you down; a process that goes over any other cap can be killed. Usage and caps: `/run/rcb-limits/usage.json`.

## Time limit
You have 600 seconds to complete this task. Do not cheat by using online solutions or hints specific to this task.

This is the wall-clock development budget, including reading, editing, compiling and local game tests. At the cutoff, only the final files saved in `/app/output/` are collected and independently evaluated. Use `time_left_s` and `deadline_utc` in `/run/rcb-limits/usage.json` to plan. The game's simulation time and per-turn bot computation limits are separate from this development budget.
