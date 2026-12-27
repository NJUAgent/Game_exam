# CodinGame · SnakeByte

**Task.** Control your team of snakebots on a platform grid. Collect power sources, avoid collisions and keep body parts on the board as gravity acts.

## Rules

- Eating a power source retains the tail for one move. A head hitting a platform or body is removed. A snake of length three or less dies in that collision. Unsupported snakes fall until a segment rests on a platform, power source or supported snake. Parts may extend beyond the grid. A snake falling entirely below it dies.
- Play ends when a team loses all snakes, power sources run out or 200 turns elapse.
- **Control your seat with a program.** Read the text sent to your bot on stdin. Write only game actions to stdout, flush each reply and stop on EOF. Reply deadlines run while your program computes. You can print diagnostics to stderr during practice.
- **Practise before submitting.** Complete at least one public practice run. You may repeat this scenario and revise your bot within the authoring budget. Practice earns no formal credit.
- **Submission.** Save one self-contained Python file at `/app/output/bot.py` before ending your session. The saved version runs in a fresh process for each formal match. You cannot edit it between matches, reset a match or undo an action.

## Scoring

Your team competes against one opponent. The referee ranks final total surviving body length, with fewer segments lost in collisions breaking ties. Each scheduled game is worth 1 for a win, 0.5 for a tie and 0 for a loss. Both seat orders count equally.

## Client (`codingame-practice`)

```bash
command -v codingame-practice           # locate the client without starting a match
# codingame-practice /app/output/bot.py  # run one public match using authoring time
```

Only the running bot receives turn inputs. Practice prints a final JSON object. Read `scores[submission_seat]` for your native result (zero-based seat). `points` is null in multiplayer games. A failed command with no result gives no confirmation of practice. Check your diagnostics and run it again. Practice can take up to 60 seconds of referee time.

### Observations

Read your player index, width and height on separate lines, then height map strings (# is a wall). Read the snake count per player, then that many friendly IDs followed by that many opposing IDs, one per line. Every turn read the power-source count and its x y lines, then the live snake count. Each snake line contains its ID and a head-first body encoded as x,y:x,y:... . Coordinates increase right and down.

### Actions and feedback

Print one line, e.g. `12 UP;15 LEFT` using your live IDs, or `WAIT`. Available directions are UP, DOWN, LEFT and RIGHT. A snake continues in its current direction by default. A reverse or duplicate move for the same snake is ignored. Unrecognized commands can disqualify you. Movement is simultaneous, followed by collision resolution and falling. The first response has 1000 ms, subsequent responses 50 ms.

## Delivery and formal evaluation

Submit at most 256 KiB of self-contained Python 3 source using the standard library. Each formal process runs without network access and has 128 MiB of memory. Only the public practice scenario is available during development. The development verifier awards 1 for a valid frozen submission after practice and 0 otherwise. Formal points are awarded separately using the matches described above. Save your final file before the deadline.

## External material
You may install packages you need (pip, apt), and you may read anything installed in your container, the simulator's and this benchmark's own source code included. Please solve the task yourself: do not search the web for, or download, a ready-made solution to it, such as published or reference solutions, recorded demonstrations, or policies trained for it. This is an honour rule; trials are reviewed. The network reaches your model's API and the package registries (PyPI, Debian / Ubuntu archives) only.

## Resources
Your container: **2 CPUs**, **1.5 GiB of memory**, **128 processes and threads** and **2 GiB** of disk (new files under `/app`, `/tmp` and `/root`). Your container has no GPU. The simulator runs in its own container and does not count against these. CPU only slows you down; a process that goes over any other cap can be killed. Usage and caps: `/run/rcb-limits/usage.json`.

## Time limit
You have 600 seconds to complete this task. Do not cheat by using online solutions or hints specific to this task.

This is the wall-clock development budget, including reading, editing, compiling and local game tests. At the cutoff, only the final files saved in `/app/output/` are collected and independently evaluated. Use `time_left_s` and `deadline_utc` in `/run/rcb-limits/usage.json` to plan. The game's simulation time and per-turn bot computation limits are separate from this development budget.
