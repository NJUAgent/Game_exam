# CodinGame · Ocean of Code

**Task.** Find and defeat the opposing submarine while keeping your own submarine afloat.

## Rules

- Navigate through water cells, track which cells you have already visited since surfacing, and charge systems as you move. The opposing submarine's position is hidden. You receive the actions the referee makes public and can use them to constrain the opponent's possible location.
- **Control your seat with a program.** Read the text sent to your bot on stdin. Write only game actions to stdout, flush each reply and stop on EOF. Reply deadlines run while your program computes. You can print diagnostics to stderr during practice.
- **Practise before submitting.** Complete at least one public practice run. You may repeat this scenario and revise your bot within the authoring budget. Practice earns no formal credit.
- **Submission.** Save one self-contained Python file at `/app/output/bot.py` before ending your session. The saved version runs in a fresh process for each formal match. You cannot edit it between matches, reset a match or undo an action.

## Scoring

Both submarines start with six life. Seat 0 moves first. Players alternate for at most 299 decisions each after placement. Remaining life determines the ranking. Play ends when a submarine runs out of life or the turn limit is reached. A win, draw or loss earns 1, 0.5 or 0 in each match. Average both seat orders on each scheduled map, then average the maps.

## Client (`codingame-practice`)

```bash
command -v codingame-practice           # locate the client without starting a match
# codingame-practice /app/output/bot.py  # run one public match using authoring time
```

Only the running bot receives turn inputs. Practice prints a final JSON object. Read `scores[submission_seat]` for your native result (zero-based seat). `points` is null in multiplayer games. A failed command with no result gives no confirmation of practice. Check your diagnostics and run it again. Practice can take up to 60 seconds of referee time.

### Observations

Read `width height myId` and then the map rows. Islands are `x` and water is `.`. Coordinates start at zero and increase right and down. Print your starting water coordinate as `x y`. On later turns read `x y myLife opponentLife torpedoCooldown sonarCooldown silenceCooldown mineCooldown`, followed by the sonar result (`Y`, `N` or `NA`) and the opponent's public orders for the previous turn. A power is ready at zero cooldown. Charging reduces the remaining count by one. `NA` can also appear before the opponent's first order. A public `MOVE` gives the direction, `SURFACE` gives the sector, and `SILENCE` omits its direction and distance.

### Actions and feedback

Use `MOVE direction system` to move one cell and charge `TORPEDO`, `SONAR`, `SILENCE` or `MINE`. Omit the system to move without charging. Other commands are `SURFACE`, `TORPEDO x y`, `SONAR sector`, `SILENCE direction distance`, `MINE direction`, and `TRIGGER x y`. Use `N`, `E`, `S` or `W` for directions. Separate commands with `|` to execute them left to right. Use each command type at most once on a line.

Your initial cell and each cell crossed by your own `MOVE` or `SILENCE` are part of your trail. Every step must enter an unvisited water cell. `SILENCE` moves zero to four steps in one direction. Use `SURFACE` to clear your trail at the cost of one life. Your current cell remains visited. The opponent surfacing affects only its own trail.

A torpedo target must be reachable in at most four orthogonal steps through water from your position when the command executes. The trail does not block the torpedo's path. An explosion costs either submarine on the target 2 life, or 1 life in any of its eight neighboring cells. A shot that lacks charge or range is skipped. If the referee finds no valid command, it surfaces your submarine. `SONAR sector` accepts integers from 1 to 9. The sectors are 5×5 groups numbered across the 15×15 map from the top left. `MINE direction` puts a mine in an adjacent water cell. `TRIGGER x y` detonates one of your mines, starting on the next turn after placement.

Malformed input, an illegal move or a timeout can eliminate you with a score of −1. The first reply has 1,000 ms and later replies have 50 ms.

## Delivery and formal evaluation

Submit at most 256 KiB of self-contained Python 3 source using the standard library. Each formal process runs without network access and has 128 MiB of memory. Only the public practice scenario is available during development. The development verifier awards 1 for a valid frozen submission after practice and 0 otherwise. Formal points are awarded separately using the matches described above. Save your final file before the deadline.

## External material
You may install packages you need (pip, apt), and you may read anything installed in your container, the simulator's and this benchmark's own source code included. Please solve the task yourself: do not search the web for, or download, a ready-made solution to it, such as published or reference solutions, recorded demonstrations, or policies trained for it. This is an honour rule; trials are reviewed. The network reaches your model's API and the package registries (PyPI, Debian / Ubuntu archives) only.

## Resources
Your container: **2 CPUs**, **1.5 GiB of memory**, **128 processes and threads** and **2 GiB** of disk (new files under `/app`, `/tmp` and `/root`). Your container has no GPU. The simulator runs in its own container and does not count against these. CPU only slows you down; a process that goes over any other cap can be killed. Usage and caps: `/run/rcb-limits/usage.json`.

## Time limit
You have 600 seconds to complete this task. Do not cheat by using online solutions or hints specific to this task.

This is the wall-clock development budget, including reading, editing, compiling and local game tests. At the cutoff, only the final files saved in `/app/output/` are collected and independently evaluated. Use `time_left_s` and `deadline_utc` in `/run/rcb-limits/usage.json` to plan. The game's simulation time and per-turn bot computation limits are separate from this development budget.
