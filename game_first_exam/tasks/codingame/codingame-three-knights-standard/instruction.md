# CodinGame · Mad Knights

**Task.** Keep your knight on the board longer than the two other players.

## Rules

- **Three knights.** Red moves first, followed by green and blue. Take turns jumping two squares along one axis and one along the other. A visited square stays blocked after its knight leaves. You are eliminated if you have no legal move. The native match has a 62-turn limit.
- **Control your seat with a program.** Read the text sent to your bot on stdin. Write only game actions to stdout, flush each reply and stop on EOF. Reply deadlines run while your program computes. You can print diagnostics to stderr during practice.
- **Practise before submitting.** Complete at least one public practice run. You may repeat this scenario and revise your bot within the authoring budget. Practice earns no formal credit.
- **Submission.** Save one self-contained Python file at `/app/output/bot.py` before ending your session. The saved version runs in a fresh process for each formal match. You cannot edit it between matches, reset a match or undo an action.

## Scoring

The referee ranks players by survival order. An illegal move or timeout disqualifies the player with a score of −1. In the formal tournament you play all six seat assignments on each scheduled map. Each comparison with an opponent earns 1 for a higher native score, 0.5 for a tie and 0 for a lower score. Average over both opponents and the six seat orders and all maps.

## Client (`codingame-practice`)

```bash
command -v codingame-practice           # locate the client without starting a match
# codingame-practice /app/output/bot.py  # run one public match using authoring time
```

Only the running bot receives turn inputs. Practice prints a final JSON object. Read `scores[submission_seat]` for your native result (zero-based seat). `points` is null in multiplayer games. A failed command with no result gives no confirmation of practice. Check your diagnostics and run it again. Practice can take up to 60 seconds of referee time.

### Observations

First read your color on one line, either `r`, `g` or `b`. On each decision read:

| Lines | Contents |
|---|---|
| Three player rows | Color, active flag (1 or 0), and last move or `null`, in red, green, blue order |
| Eight board rows | Rank 8 down to 1, files a through h. A dot is free, # is blocked, and a color letter is a knight. |
| One count, then that many lines | Number of legal destinations followed by one algebraic coordinate per line |

### Actions and feedback

Print one of the listed destinations, or `random` to let the referee choose a legal move. Flush stdout after each line. The first response has 1,000 ms and later responses have 100 ms.

## Delivery and formal evaluation

Submit at most 256 KiB of self-contained Python 3 source using the standard library. Each formal process runs without network access and has 128 MiB of memory. Only the public practice scenario is available during development. The development verifier awards 1 for a valid frozen submission after practice and 0 otherwise. Formal points are awarded separately using the matches described above. Save your final file before the deadline.

## External material
You may install packages you need (pip, apt), and you may read anything installed in your container, the simulator's and this benchmark's own source code included. Please solve the task yourself: do not search the web for, or download, a ready-made solution to it, such as published or reference solutions, recorded demonstrations, or policies trained for it. This is an honour rule; trials are reviewed. The network reaches your model's API and the package registries (PyPI, Debian / Ubuntu archives) only.

## Resources
Your container: **2 CPUs**, **1.5 GiB of memory**, **128 processes and threads** and **2 GiB** of disk (new files under `/app`, `/tmp` and `/root`). Your container has no GPU. The simulator runs in its own container and does not count against these. CPU only slows you down; a process that goes over any other cap can be killed. Usage and caps: `/run/rcb-limits/usage.json`.

## Time limit
You have 600 seconds to complete this task. Do not cheat by using online solutions or hints specific to this task.

This is the wall-clock development budget, including reading, editing, compiling and local game tests. At the cutoff, only the final files saved in `/app/output/` are collected and independently evaluated. Use `time_left_s` and `deadline_utc` in `/run/rcb-limits/usage.json` to plan. The game's simulation time and per-turn bot computation limits are separate from this development budget.
