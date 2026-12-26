# CodinGame · Bender – Episode 4

**Task.** Write a solver that reads a maze and produces a short movement program to bring Bender to Fry.

## Rules

- The top left is `(0,0)`. Right increases x and down increases y. A blocked move leaves Bender in place. Entering an active field or pushing a ball onto Fry loses the game.
- **Control your seat with a program.** Read the text sent to your bot on stdin. Write only game actions to stdout, flush each reply and stop on EOF. Reply deadlines run while your program computes. You can print diagnostics to stderr during practice.
- **Practise before submitting.** Complete at least one public practice run. You may repeat this scenario and revise your bot within the authoring budget. Practice earns no formal credit.
- **Submission.** Save one self-contained Python file at `/app/output/bot.py` before ending your session. The saved version runs in a fresh process for each formal match. You cannot edit it between matches, reset a match or undo an action.

## Scoring

An unsuccessful native result earns zero. For a successful result the reward is the map's fixed reference length divided by the length of your output line, capped at 1. All characters including function definitions and separators count. The exam averages the scheduled map scores.

## Client (`codingame-practice`)

```bash
command -v codingame-practice           # locate the client without starting a match
# codingame-practice /app/output/bot.py  # run one public match using authoring time
```

Only the running bot receives turn inputs. Practice prints a final JSON object. Read `scores[submission_seat]` for your native result (zero-based seat). `points` gives the output length. Check the success flag in `scores` first. A failed command with no result gives no confirmation of practice. Check your diagnostics and run it again. Practice can take up to 60 seconds of referee time.

### Observations

Read width and height, then height grid lines (. empty, # wall, + movable ball), start x y, goal x y and switch count. Each switch row gives switch x y, field x y and an initial flag (1 active). Entering a switch with the robot or pushing a ball onto it toggles its field. Pushing requires a free square behind the ball. Avoid active fields and keep balls off the goal.

### Actions and feedback

Print one line containing the entire movement program. Use U,D,L,R for cardinal steps and digits 1–9 to call numbered functions. Append definitions after semicolons, e.g. `11;RD` calls function 1 twice. Calls can nest or recurse. A missing definition loses the game. Calls and returns also consume interpreter turns within the 1,000-turn limit. Send the program once within 1,000 ms.

## Delivery and formal evaluation

Submit at most 256 KiB of self-contained Python 3 source using the standard library. Each formal process runs without network access and has 128 MiB of memory. Only the public practice scenario is available during development. The development verifier awards 1 for a valid frozen submission after practice and 0 otherwise. Formal points are awarded separately using the matches described above. Save your final file before the deadline.

## External material
You may install packages you need (pip, apt), and you may read anything installed in your container, the simulator's and this benchmark's own source code included. Please solve the task yourself: do not search the web for, or download, a ready-made solution to it, such as published or reference solutions, recorded demonstrations, or policies trained for it. This is an honour rule; trials are reviewed. The network reaches your model's API and the package registries (PyPI, Debian / Ubuntu archives) only.

## Resources
Your container: **2 CPUs**, **1.5 GiB of memory**, **128 processes and threads** and **2 GiB** of disk (new files under `/app`, `/tmp` and `/root`). Your container has no GPU. The simulator runs in its own container and does not count against these. CPU only slows you down; a process that goes over any other cap can be killed. Usage and caps: `/run/rcb-limits/usage.json`.

## Time limit
You have 600 seconds to complete this task. Do not cheat by using online solutions or hints specific to this task.

This is the wall-clock development budget, including reading, editing, compiling and local game tests. At the cutoff, only the final files saved in `/app/output/` are collected and independently evaluated. Use `time_left_s` and `deadline_utc` in `/run/rcb-limits/usage.json` to plan. The game's simulation time and per-turn bot computation limits are separate from this development budget.
