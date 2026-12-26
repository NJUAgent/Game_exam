# CodinGame · Mean Max

**Task.** Collect more water than two rivals. Control three vehicles and account for inertia, collisions and their distinct roles.

## Rules

- The Reaper gathers water from wrecks. A Destroyer can ram a tanker to create a wreck. The Doof generates rage that your team spends on skills. All commands resolve in the same round. Each Reaper inside a wreck can take one water per round while supplies last, unless covered by oil. The game can end at 50 water or after 200 rounds.
- **Control your seat with a program.** Read the text sent to your bot on stdin. Write only game actions to stdout, flush each reply and stop on EOF. Reply deadlines run while your program computes. You can print diagnostics to stderr during practice.
- **Practise before submitting.** Complete at least one public practice run. You may repeat this scenario and revise your bot within the authoring budget. Practice earns no formal credit.
- **Submission.** Save one self-contained Python file at `/app/output/bot.py` before ending your session. The saved version runs in a fresh process for each formal match. You cannot edit it between matches, reset a match or undo an action.

## Scoring

Native water scores determine the ranking. Each comparison with an opponent earns 1, 0.5 or 0 for a higher, equal or lower score. Average the two opponent comparisons and all six seat orders per seed, then average the seeds.

## Client (`codingame-practice`)

```bash
command -v codingame-practice           # locate the client without starting a match
# codingame-practice /app/output/bot.py  # run one public match using authoring time
```

Only the running bot receives turn inputs. Practice prints a final JSON object. Read `scores[submission_seat]` for your native result (zero-based seat). `points` is null in multiplayer games. A failed command with no result gives no confirmation of practice. Check your diagnostics and run it again. Practice can take up to 60 seconds of referee time.

### Observations

Read six lines, your score followed by the two opponent scores, then your rage followed by the two opponent rage values. Read the unit count and that many lines of `id type player mass radius x y vx vy extra extra2`. Player 0 is your team in your input, 1 and 2 are the other teams, and -1 is neutral. Types 0, 1 and 2 are the three vehicles in output order. Types 3 and 4 are tankers and wrecks. Types 5 and 6 are mass and oil zones. The arena is centered at (0,0) with radius 6,000. A wreck's extra field holds its remaining water.

### Actions and feedback

Print three lines in Reaper, Destroyer and Doof order. Each line is `x y power` (thrust from 0 to 300), `SKILL x y`, or `WAIT`. Skills share rage, target within 2,000 units and affect a radius of 1,000. Reaper spends 30 to add 10 mass for three rounds, Destroyer spends 60 for an immediate outward push, Doof spends 30 for oil that suppresses harvesting and friction for three rounds. A failed skill consumes the action. `WAIT` retains inertia. The first response has 1,000 ms and subsequent responses have 50 ms.

## Delivery and formal evaluation

Submit at most 256 KiB of self-contained Python 3 source using the standard library. Each formal process runs without network access and has 128 MiB of memory. Only the public practice scenario is available during development. The development verifier awards 1 for a valid frozen submission after practice and 0 otherwise. Formal points are awarded separately using the matches described above. Save your final file before the deadline.

## External material
You may install packages you need (pip, apt), and you may read anything installed in your container, the simulator's and this benchmark's own source code included. Please solve the task yourself: do not search the web for, or download, a ready-made solution to it, such as published or reference solutions, recorded demonstrations, or policies trained for it. This is an honour rule; trials are reviewed. The network reaches your model's API and the package registries (PyPI, Debian / Ubuntu archives) only.

## Resources
Your container: **2 CPUs**, **1.5 GiB of memory**, **128 processes and threads** and **2 GiB** of disk (new files under `/app`, `/tmp` and `/root`). Your container has no GPU. The simulator runs in its own container and does not count against these. CPU only slows you down; a process that goes over any other cap can be killed. Usage and caps: `/run/rcb-limits/usage.json`.

## Time limit
You have 600 seconds to complete this task. Do not cheat by using online solutions or hints specific to this task.

This is the wall-clock development budget, including reading, editing, compiling and local game tests. At the cutoff, only the final files saved in `/app/output/` are collected and independently evaluated. Use `time_left_s` and `deadline_utc` in `/run/rcb-limits/usage.json` to plan. The game's simulation time and per-turn bot computation limits are separate from this development budget.
