# Factorio · Military science packs throughput

You control one factory in the original FLE Lab-play scenario. You start with the scenario's standard resources and one persistent Python REPL.

**Task.** Build a self-supplying factory with the FLE API. Aim to produce at least 16 military science packs automatically per 60 in-game seconds.

**Difficulty** Hard. Coordinate ammunition, grenades and walls across several research and manufacturing stages.

## Rules
- **Drive the factory with a program.** Submit Python code through the client. A submission may contain multiple FLE calls. FLE allows 120 wall-clock seconds for the submitted code, including tool waits. Split long programs into smaller submissions. A timeout spends one submission and keeps changes already applied.
- **One episode.** You get at most 64 accepted submissions. You have one hour. There is no reset or undo. Finish your answer early to hand in the current factory, or use all 64 submissions. A peak of 16 does not stop the episode.
- **Keep your control code.** Save the Python files you submit in `/app/output/`.

## Scoring
After hand-in the engine runs two tests without further control. Only machine production counts. Each minute is 3,600 game ticks.

- **Peak, 10 points.** Best 60-second output during native checks or the first five minutes of the untouched factory, divided by 16 and capped at 1.
- **Sustained output, 20 points.** The untouched factory runs for five game minutes without refilling or emptying any storage.
- **Automation, 70 points.** An empty replica keeps the buildings, layout, connections, recipes, research and remaining deposits. It has no player, stock, fuel or work in progress. It receives temporary electricity for three game minutes, then runs independently for five measured minutes. During measurement, new supplies at every recipe stage, including mined inputs, must cover 80 finished units for full credit. The least supplied ingredient's fraction of this requirement caps the automation fraction.

For each five-minute test the fraction is the smaller of total output divided by 80 and the sum of each minute's output capped at 12 divided by 60. Multiply each fraction by its point value. Full credit needs 80 units per test and at least 12 in each minute. Arrange automated removal of finished products to avoid blocking production.

## Client
```python
from pathlib import Path

from fle_client import game_client

game = game_client()
print(game.spec()["system_prompt"])  # FLE tools, arguments and examples
obs = game.observe()
print(obs["observation"])            # inventory and nearby entities
# Source is evaluated in the live REPL and spends one submission.
# reply = game.step(Path("/app/output/program.py").read_text(), expected_step=obs["step"])
```

### Observations
`spec()`, `observe()`, and `status()` do not spend submissions. `status()` gives the current `step` and whether the episode is `done`.

### Actions and feedback
Each accepted source runs in the same Python namespace. Submit game-tool calls, data operations and Python control flow such as assignments, conditionals and for loops. Run imports, file access and general Python in your local controller. Read `result`, `error_occurred`, and `step` from the reply. The step `reward` is the native peak item count and `native_goal` reports whether it reached 16. Final points are calculated after hand-in. Stop when `done` is true. If a response is lost, check `status()`. If it reports a fault, stop. Otherwise, resend only the same source and expected step to retrieve the cached reply. A temporary observation failure can be retried.

Use native technology IDs as strings with `set_research` when the FLE enum is missing or out of date. This build recognizes `"military-science-pack"`. A known technology can still be locked until its prerequisites are met.

## External material
The network is open. You may install packages, consult public documentation and adapt general-purpose tools. Record your sources. You may inspect installed files, including the benchmark source. Do not look up a ready-made solution or recorded run for this exact task. Trials are reviewed.

## Resources
Your container: **1 CPUs**, **2 GiB of memory**, **256 processes and threads** and **2 GiB** of disk (new files under `/app`, `/tmp` and `/root`). Your container has no GPU. The simulator (`sim`) and `engine` run in containers of their own and do not count against these. CPU only slows you down; a process that goes over any other cap can be killed. Usage and caps: `/run/rcb-limits/usage.json`.

## Time limit
You have 3600 seconds to complete this task. Do not cheat by using online solutions or hints specific to this task.

Planning, tool calls and native execution share this hour. Check `time_left_s` in the public observation. At cutoff no new submission is accepted. An admitted program may finish under its original execution limit. The two unattended production tests run after control ends.
