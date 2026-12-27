# CodinGame · Olymbits

Three players compete in hurdles, archery, speed skating and diving. The same direction controls all four events.

**Task.** Win medals across the four events to finish above both opponents.

## Rules

- **Three seats.** Your bot plays all six seat assignments against the same two opponents on each scheduled seed. A match runs for at most 100 rounds and can end early if fewer than two players remain active.
- **Control your seat with a program.** Read the text sent to your bot on stdin. Write only game actions to stdout, flush each reply and stop on EOF. Reply deadlines run while your program computes. You can print diagnostics to stderr during practice.
- **Practise before submitting.** Complete at least one public practice run. You may repeat this scenario and revise your bot within the authoring budget. Practice earns no formal credit.
- **Submission.** Save one self-contained Python file at `/app/output/bot.py` before ending your session. The saved version runs in a fresh process for each formal match. You cannot edit it between matches, reset a match or undo an action.

## Scoring

An event contributes three points per gold medal and one per silver medal. Multiply the four event scores to get the native total. Each match gives win credit against each opponent separately. A win is 1, a tie is 0.5, and a loss is 0. Average the two opponent comparisons, then over six seat orders per seed and across seeds. Tied players receive the same best medal for their place. The referee assigns -1 to a disqualified bot.

## Client (`codingame-practice`)

```bash
command -v codingame-practice           # locate the client without starting a match
# codingame-practice /app/output/bot.py  # run one public match using authoring time
```

Only the running bot receives turn inputs. Practice prints a final JSON object. Read `scores[submission_seat]` for your native result (zero-based seat). `points` is null in multiplayer games. A failed command with no result gives no confirmation of practice. Check your diagnostics and run it again. Practice can take up to 60 seconds of referee time.

### Observations

First read your player ID (0, 1 or 2) and the number of events on separate lines. Each round starts with three scoreboard rows in player ID order. A row has the total score and then four triples of gold, silver and bronze medal counts, in event order. Read four event lines after this. Each line has a state string followed by seven integers, numbered 0 to 6 here.

| Event | State string | Registers |
|---|---|---|
| Hurdles | Track, with `#` for hurdles | 0–2 positions, 3–5 stun timers |
| Archery | Remaining wind strengths in order | 0–5 cursor positions as three `(x,y)` pairs |
| Speed skating | The current ordering of the letters U, D, L and R | 0–2 positions, 3–5 risk or negative stun counters, 6 turns remaining |
| Diving | Remaining sequence of U, D, L and R to match | 0–2 points, 3–5 current combo lengths |

Unused registers are padding. `GAME_OVER` marks an event that is between heats. The four input lines remain in the listed order.

### Actions and feedback

Send exactly one of `UP`, `DOWN`, `LEFT` or `RIGHT`. In hurdles, LEFT, DOWN and RIGHT move up to one, two and three cells respectively. UP moves up to two cells and jumps only over the first cell. Hitting a hurdle stops movement and stuns for three turns. The first finisher ends the heat. Rank by distance advanced.

- **Archery.** Move by the first wind digit in the chosen direction, clamping each axis to −20…20. Up decreases y. Closest to the origin wins when wind runs out.
- **Skating.** Direction indices 0–3 advance 1, 2, 2, 3 spaces and change risk by −1, 0, +1, +2 respectively. Sharing a space on the ten-space loop adds 2 risk. At 5 or more, risk resets and you miss two turns. Greatest total progress wins.
- **Diving.** Match the first letter to increase your combo by one and add the new combo to your points. A miss resets the combo. Highest points win.

`print("UP", flush=True)` illustrates the output syntax. The first response has 1,000 ms and subsequent responses have 50 ms.

## Delivery and formal evaluation

Submit at most 256 KiB of self-contained Python 3 source using the standard library. Each formal process runs without network access and has 128 MiB of memory. Only the public practice scenario is available during development. The development verifier awards 1 for a valid frozen submission after practice and 0 otherwise. Formal points are awarded separately using the matches described above. Save your final file before the deadline.

## External material
You may install packages you need (pip, apt), and you may read anything installed in your container, the simulator's and this benchmark's own source code included. Please solve the task yourself: do not search the web for, or download, a ready-made solution to it, such as published or reference solutions, recorded demonstrations, or policies trained for it. This is an honour rule; trials are reviewed. The network reaches your model's API and the package registries (PyPI, Debian / Ubuntu archives) only.

## Resources
Your container: **2 CPUs**, **1.5 GiB of memory**, **128 processes and threads** and **2 GiB** of disk (new files under `/app`, `/tmp` and `/root`). Your container has no GPU. The simulator runs in its own container and does not count against these. CPU only slows you down; a process that goes over any other cap can be killed. Usage and caps: `/run/rcb-limits/usage.json`.

## Time limit
You have 600 seconds to complete this task. Do not cheat by using online solutions or hints specific to this task.

This is the wall-clock development budget, including reading, editing, compiling and local game tests. At the cutoff, only the final files saved in `/app/output/` are collected and independently evaluated. Use `time_left_s` and `deadline_utc` in `/run/rcb-limits/usage.json` to plan. The game's simulation time and per-turn bot computation limits are separate from this development budget.
