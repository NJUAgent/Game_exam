# CodinGame · Code a la Mode

**Task.** Cook and deliver orders in a shared kitchen. Three chefs enter the match and every pair cooks one round together. Your score is the sum from the two rounds you play.

Read the offline **Code à la Mode · Kitchen reference** with `cat /app/manual.md` during authoring. This starts no match.

## Rules

- Work with the partner currently in the kitchen. Take a dish, assemble ingredients, and deliver a matching order through the window. Both chefs share each round's points. Ingredient crates, the chopping board and the oven serve both chefs. The window consumes even an unmatched dish. Check the current orders first. See the kitchen reference for recipes, transfers and oven timers.
- **Control your seat with a program.** Read the text sent to your bot on stdin. Write only game actions to stdout, flush each reply and stop on EOF. Reply deadlines run while your program computes. You can print diagnostics to stderr during practice.
- **Practise before submitting.** Complete at least one public practice run. You may repeat this scenario and revise your bot within the authoring budget. Practice earns no formal credit.
- **Submission.** Save one self-contained Python file at `/app/output/bot.py` before ending your session. The saved version runs in a fresh process for each formal match. You cannot edit it between matches, reset a match or undo an action.

## Scoring

The referee sums your two shared kitchen scores for the native ranking. A disqualified chef is ranked by the native result. Compare your native score separately against each other chef, earning 1 for a win, 0.5 for a tie and 0 for a loss. Average over both comparisons and all six seat orders per seed, then over the scheduled seeds.

## Client (`codingame-practice`)

```bash
command -v codingame-practice           # locate the client without starting a match
# codingame-practice /app/output/bot.py  # run one public match using authoring time
```

Only the running bot receives turn inputs. Practice prints a final JSON object. Read `scores[submission_seat]` for your native result (zero-based seat). `points` is null in multiplayer games. A failed command with no result gives no confirmation of practice. Check your diagnostics and run it again. Practice can take up to 60 seconds of referee time.

### Observations

Once at the start of the match, read the number of possible orders, their item strings and awards, then the seven rows of the 11-column kitchen. The map uses `.` for walkable cells, `#` for ordinary tables, and `0` and `1` for chef spawn cells. Special stations are `D` dishes, `W` window, `B` blueberries, `I` ice cream, `S` strawberries, `C` chopping board, `H` dough and `O` oven.

For each action, read the current round’s turns remaining, your `x y item`, your partner's `x y item`, the number of occupied tables and their `x y item` rows, the oven contents and timer, then the number of orders waiting and their `item award` rows. Coordinates are zero-based. A held-item field of `NONE` means empty hands. The turn counter starts again when the referee pairs you with another chef. Keep reading the same per-action format after a counter reaches zero or increases. The referee sends the list of possible orders and the map once per match.

### Actions and feedback

Print `MOVE x y`, `USE x y`, or `WAIT`. `USE` interacts with a table or station one square away, including diagonally. From farther away it only moves you closer. Check your next hand and table state. Only the active chef receives input on a given turn. The first reply has 1,000 ms and subsequent replies have 50 ms.

## Delivery and formal evaluation

Submit at most 256 KiB of self-contained Python 3 source using the standard library. Each formal process runs without network access and has 128 MiB of memory. Only the public practice scenario is available during development. The development verifier awards 1 for a valid frozen submission after practice and 0 otherwise. Formal points are awarded separately using the matches described above. Save your final file before the deadline.

## External material
You may install packages you need (pip, apt), and you may read anything installed in your container, the simulator's and this benchmark's own source code included. Please solve the task yourself: do not search the web for, or download, a ready-made solution to it, such as published or reference solutions, recorded demonstrations, or policies trained for it. This is an honour rule; trials are reviewed. The network reaches your model's API and the package registries (PyPI, Debian / Ubuntu archives) only.

## Resources
Your container: **2 CPUs**, **1.5 GiB of memory**, **128 processes and threads** and **2 GiB** of disk (new files under `/app`, `/tmp` and `/root`). Your container has no GPU. The simulator runs in its own container and does not count against these. CPU only slows you down; a process that goes over any other cap can be killed. Usage and caps: `/run/rcb-limits/usage.json`.

## Time limit
You have 600 seconds to complete this task. Do not cheat by using online solutions or hints specific to this task.

This is the wall-clock development budget, including reading, editing, compiling and local game tests. At the cutoff, only the final files saved in `/app/output/` are collected and independently evaluated. Use `time_left_s` and `deadline_utc` in `/run/rcb-limits/usage.json` to plan. The game's simulation time and per-turn bot computation limits are separate from this development budget.
