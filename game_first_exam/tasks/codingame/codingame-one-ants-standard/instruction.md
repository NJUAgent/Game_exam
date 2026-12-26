# CodinGame · Ants

You control a colony on a graph of hexagonal cells. Crystals score points. Eggs grow your colony.

**Task.** Direct your ants to harvest crystals and beat your opponent.

## Rules

- **League 3.** Play both seat orders against the fixed strong opponent on each scheduled seed. The practice opponent may differ from the formal opponent. The match stops when crystals run out, when the remaining crystals cannot change the lead, or when the referee reaches its turn limit of 100.
- Beacons last one turn. Relative strength allocates ants among targets. Ants move at most one edge, then harvest eggs before crystals. A resource needs a continuous chain of your ants to a base. The strongest chain carries up to its smallest ant count, limited by remaining resources. At a contested cell, the weaker connection to base cannot carry through it. Eggs add ants at your bases.
- **Control your seat with a program.** Read the text sent to your bot on stdin. Write only game actions to stdout, flush each reply and stop on EOF. Reply deadlines run while your program computes. You can print diagnostics to stderr during practice.
- **Practise before submitting.** Complete at least one public practice run. You may repeat this scenario and revise your bot within the authoring budget. Practice earns no formal credit.
- **Submission.** Save one self-contained Python file at `/app/output/bot.py` before ending your session. The saved version runs in a fresh process for each formal match. You cannot edit it between matches, reset a match or undo an action.

## Scoring

Harvested crystals give one point each. If crystal scores tie between active players, the referee compares their remaining ant counts. A win, draw or loss earns 1, 0.5 or 0. Average the seat-balanced credits across the scheduled seeds. The referee assigns -1 to a disqualified bot.

## Client (`codingame-practice`)

```bash
command -v codingame-practice           # locate the client without starting a match
# codingame-practice /app/output/bot.py  # run one public match using authoring time
```

Only the running bot receives turn inputs. Practice prints a final JSON object. Read `scores[submission_seat]` for your native result (zero-based seat). `points` is null in multiplayer games. A failed command with no result gives no confirmation of practice. Check your diagnostics and run it again. Practice can take up to 60 seconds of referee time.

### Observations

Read the following initial lines once, before the first round.

| Line | Fields |
|---|---|
| 1 | Number of cells |
| For each cell, in ID order | Resource type, initial amount, six neighbour IDs |
| After the cells | Number of bases per side |
| Next two lines | Your base IDs, then the opponent's base IDs |

Cell IDs start at zero. A neighbour ID of -1 means that direction is missing. Resource types are 0 for empty, 1 for eggs, and 2 for crystals. Each round, for every cell in the same order, read `remaining_resources my_ants opponent_ants`. League 3 has no separate score lines.

### Actions and feedback

- `BEACON cell strength` sets a beacon on one cell. Ants take shortest paths to assigned beacons.
- `LINE start end strength` places beacons on the referee's shortest path between those cells.
- `WAIT` issues no commands.

Put multiple commands on the same line, separated by semicolons. Use valid cell IDs and positive integers for active beacon strengths. `print("WAIT", flush=True)` illustrates the output syntax. The first response has 1,000 ms and each subsequent response has 100 ms.

## Delivery and formal evaluation

Submit at most 256 KiB of self-contained Python 3 source using the standard library. Each formal process runs without network access and has 128 MiB of memory. Only the public practice scenario is available during development. The development verifier awards 1 for a valid frozen submission after practice and 0 otherwise. Formal points are awarded separately using the matches described above. Save your final file before the deadline.

## External material
You may install packages you need (pip, apt), and you may read anything installed in your container, the simulator's and this benchmark's own source code included. Please solve the task yourself: do not search the web for, or download, a ready-made solution to it, such as published or reference solutions, recorded demonstrations, or policies trained for it. This is an honour rule; trials are reviewed. The network reaches your model's API and the package registries (PyPI, Debian / Ubuntu archives) only.

## Resources
Your container: **2 CPUs**, **1.5 GiB of memory**, **128 processes and threads** and **2 GiB** of disk (new files under `/app`, `/tmp` and `/root`). Your container has no GPU. The simulator runs in its own container and does not count against these. CPU only slows you down; a process that goes over any other cap can be killed. Usage and caps: `/run/rcb-limits/usage.json`.

## Time limit
You have 600 seconds to complete this task. Do not cheat by using online solutions or hints specific to this task.

This is the wall-clock development budget, including reading, editing, compiling and local game tests. At the cutoff, only the final files saved in `/app/output/` are collected and independently evaluated. Use `time_left_s` and `deadline_utc` in `/run/rcb-limits/usage.json` to plan. The game's simulation time and per-turn bot computation limits are separate from this development budget.
