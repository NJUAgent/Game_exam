# CodinGame · Seabed Security

You control two underwater drones. Scan fish and bring their scans back to the surface without losing them to monsters.

**Task.** Bank more scan points than your opponent.

## Rules

- **League 4.** Your bot plays both seat orders on each scheduled seed. The match can end early and has at most 200 game rounds. Only the player's own public observations are available to the program.
- **Control your seat with a program.** Read the text sent to your bot on stdin. Write only game actions to stdout, flush each reply and stop on EOF. Reply deadlines run while your program computes. You can print diagnostics to stderr during practice.
- **Practise before submitting.** Complete at least one public practice run. You may repeat this scenario and revise your bot within the authoring budget. Practice earns no formal credit.
- **Submission.** Save one self-contained Python file at `/app/output/bot.py` before ending your session. The saved version runs in a fresh process for each formal match. You cannot edit it between matches, reset a match or undo an action.

## Scoring

A banked fish scores 1, 2 or 3 points for type 0, 1 or 2. Completing a colour adds 3 points. Completing a type adds 4 points. Being first to bank a fish or finish a set adds the same amount again. In normal play, scans bank at `y <= 500`. At normal score settlement, the referee also banks scans still carried by drones. A win, draw, or loss is worth 1, 0.5, or 0 respectively, averaged over both seats and all scheduled seeds. The referee assigns -1 to a disqualified bot.

## Client (`codingame-practice`)

```bash
command -v codingame-practice           # locate the client without starting a match
# codingame-practice /app/output/bot.py  # run one public match using authoring time
```

Only the running bot receives turn inputs. Practice prints a final JSON object. Read `scores[submission_seat]` for your native result (zero-based seat). `points` is null in multiplayer games. A failed command with no result gives no confirmation of practice. Check your diagnostics and run it again. Practice can take up to 60 seconds of referee time.

### Observations

At startup, read the creature count, then that many rows of `id color type`. Creatures with negative types are monsters and do not score. Each round starts with your score and the opponent's score on separate lines. Then read the following seven sections in order. Each section has its row count on a separate line.

| Section | Row fields |
|---|---|
| Your banked scans | Creature ID |
| Opponent's banked scans | Creature ID |
| Your drones | `id x y emergency battery` |
| Opponent's drones | `id x y emergency battery` |
| Scans carried by either player's drones | `drone_id creature_id` |
| Creatures visible to you | `creature_id x y vx vy` |
| Radar hints for your drones | `drone_id creature_id quadrant` |

The origin is the upper left. Coordinates run from 0 to 9,999, rightward and downward. In a radar hint, `TL`, `TR`, `BL`, and `BR` are positions relative to the specified drone. Radar provides a quadrant, so an unseen creature's exact coordinates are unavailable. A monster coming within 500 units during movement causes an emergency. The drone loses unbanked scans and rises 300 units per turn until repaired at y = 0.

### Actions and feedback

Use `MOVE x y light` to move up to 600 units toward a position or `WAIT light` to sink by up to 300 units. Use integer coordinates and set `light` to 0 or 1. Fish within 800 units are scanned automatically. Light costs 5 battery for a 2,000-unit radius and requires at least 5 charge. Otherwise battery recovers by 1 up to 30. Light can attract monsters. Send one line for every own drone, including a drone in emergency. `print("WAIT 0", flush=True)` illustrates one drone's output syntax. The first set of responses has 1,000 ms and each later set has 50 ms.

## Delivery and formal evaluation

Submit at most 256 KiB of self-contained Python 3 source using the standard library. Each formal process runs without network access and has 128 MiB of memory. Only the public practice scenario is available during development. The development verifier awards 1 for a valid frozen submission after practice and 0 otherwise. Formal points are awarded separately using the matches described above. Save your final file before the deadline.

## External material
You may install packages you need (pip, apt), and you may read anything installed in your container, the simulator's and this benchmark's own source code included. Please solve the task yourself: do not search the web for, or download, a ready-made solution to it, such as published or reference solutions, recorded demonstrations, or policies trained for it. This is an honour rule; trials are reviewed. The network reaches your model's API and the package registries (PyPI, Debian / Ubuntu archives) only.

## Resources
Your container: **2 CPUs**, **1.5 GiB of memory**, **128 processes and threads** and **2 GiB** of disk (new files under `/app`, `/tmp` and `/root`). Your container has no GPU. The simulator runs in its own container and does not count against these. CPU only slows you down; a process that goes over any other cap can be killed. Usage and caps: `/run/rcb-limits/usage.json`.

## Time limit
You have 600 seconds to complete this task. Do not cheat by using online solutions or hints specific to this task.

This is the wall-clock development budget, including reading, editing, compiling and local game tests. At the cutoff, only the final files saved in `/app/output/` are collected and independently evaluated. Use `time_left_s` and `deadline_utc` in `/run/rcb-limits/usage.json` to plan. The game's simulation time and per-turn bot computation limits are separate from this development budget.
