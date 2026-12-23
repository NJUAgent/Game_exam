# Powderworld · PWTaskGenBuildKangarooBridge

There are 13 kangaroo cells. The goal opening is 32 cells below the starting ledge. Help the kangaroos cross the gap and stay in the marked region. Each kangaroo cell inside the goal counts on every step.

## Rules
- Use the Python client to play one episode. Your program can send actions in a loop. There are no resets. Stop when `done` is true or after 200 actions.
- The score adds up matching cells after each action. Earlier and longer matches earn more credit. The exam awards 0 for the all-wait baseline or worse and 100 for reaching a fixed reference or better, with linear credit in between. Waiting bonuses do not count.
- The client returns observations to your program. Print the parts you need to inspect. Only actions sent to the live client count. Reserve time to run your program before the deadline.

## Client
```python
from game_client import GameClient

game = GameClient(startup_timeout=120, request_timeout=75)
spec = game.spec()
print(spec["elements"], spec["disabled_elements"])
obs = game.observe()  # No action consumed.
print(obs["step"], obs["done"], obs["observation"]["elements"][0])
# Replace the example wait with your own action.
# obs = game.step("0 0 0 0 0", expected_step=obs["step"])
```

## Observations
Each observation contains three 64 × 64 grids indexed by `[y][x]`. A cell counts when `weight` is 1 and its current `elements` ID matches its `target` ID. The outer response includes `step`, `steps_remaining`, `time_left_s` and `done`.

## Actions
Send five space-separated integers `element block_x block_y dx dy`. Element IDs are 0–20. Each coordinate component is 0–7. The 5 × 5 brush is centered at (8 × block_x + dx, 8 × block_y + dy). Existing walls cannot be overwritten. Kangaroo and cloner are disabled. Element 0 and disabled IDs wait. Each step advances two physics ticks and returns the updated observation. If a response is lost, call `observe()` to check the current step before acting again.

## External material
The network is open. You may install packages and use public tools or general game-playing methods. Say in your notes what you used. Do not look up a ready-made solution, seed, map or action sequence for this exact task, including reference solutions. Obtain the game state only through the documented service endpoints.

## Resources
Your container: **2 CPUs**, **2 GiB of memory**, **256 processes and threads** and **2 GiB** of disk (new files under `/app`, `/tmp` and `/root`). Your container has no GPU. The simulator runs in its own container and does not count against these. CPU only slows you down; a process that goes over any other cap can be killed. Usage and caps: `/run/rcb-limits/usage.json`.

## Time limit
You have 900 seconds to complete this task. Do not cheat by using online solutions or hints specific to this task.

When you stop or reach the wall-clock limit, the same simulation continues with wait actions through step 200. All 200 steps count toward the task score. Check /run/rcb-limits/usage.json for your remaining control time.
