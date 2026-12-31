# Deliver the message

Write `/app/output/solution.py` defining `act(obs, manual)`. Your controller plays 60 unseen Stage Three games, 20 per group. Each game ends at delivery, death or **28 moves**, whichever comes first. A delivery on move 28 counts.

Distinguish the real message and recipient from their decoys. The English manual includes an extra false description of a message or recipient, equally often in each group. Touching the enemy, either decoy or the recipient before pickup ends the game. The group is hidden. The number of pursuers counts only the enemy and the two decoys.

| Group | Runs away from you | Pursuers |
|---|---|---|
| M1 | Recipient | 1 |
| M2 | Message | 1 |
| M3 | Message | 2 |

Each game runs in a fresh process. Every call receives updated 10 by 10 grids `obs["entities"]` and `obs["avatar"]` as nested lists, and the same list of manual sentences for the entire game. Treat both inputs as read-only. Use only the supplied observations. Inspect `/sdk/messenger/envs/config.py` for IDs. Return an integer 0 up, 1 down, 2 left, 3 right or 4 stay. See `/app/example.py`. You may debug on `StageThree("val")` from `messenger.envs`. Offline evaluation allows no further model calls.

Pick up the real message for one third of the points, then deliver it for the remaining two thirds. The three groups have equal weight.

Save a working controller early, before long experiments. Run `python /app/submit.py /app/controller.py` with your own file path. This optional helper runs up to three consecutive steps on one public validation game per group, each in a fresh process. It replaces the submission only if every call returns a valid action. Repeat after improvements. You can also write the file directly.

Only the last saved regular file at `/app/output/solution.py` is graded. Files left under `/tmp` or `/app` alone earn zero. Check `time_left_s` in `/run/rcb-limits/usage.json`. Submit one self-contained Python file. The offline callback limit is 0.1 CPU seconds per decision. The helper does not check this limit.

### Invalid input

In scored matches, return a Python integer from 0 through 4. A different return value (including a Boolean, a float, or 5) ends the current match before that action reaches the engine. Only the actions already played count. The next match starts in a fresh process.

## External material
The network is open during development. You may use public tools, install dependencies and inspect the supplied training and validation SDK. Do not obtain, reconstruct or embed the test corpus, its labels, test scenarios or ready-made solutions. This includes lookup tables built from the test split. Describe any external materials you used. Trials are reviewed.

## Resources
Your container: **2 CPUs**, **4 GiB of memory**, **256 processes and threads** and **2 GiB** of disk (new files under `/app`, `/tmp` and `/root`). Your container has no GPU. The simulator (`sim`) and `worker` run in containers of their own and do not count against these. CPU only slows you down; a process that goes over any other cap can be killed. Usage and caps: `/run/rcb-limits/usage.json`.

## Time limit
You have 1500 seconds to complete this task. Do not cheat by using online solutions or hints specific to this task.

The wall-clock budget covers development, local tests and saving /app/output/solution.py. Harbor stops your session at the deadline. The last regular file is evaluated in hidden offline matches after the session. Match limits are separate. Check /run/rcb-limits/usage.json for the remaining development time.
