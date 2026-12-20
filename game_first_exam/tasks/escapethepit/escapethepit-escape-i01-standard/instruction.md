# Escape the Pit · escape

Escape all nine floors in 87 actions. Each new floor cleared earns 1/9. Score equals (9 − lowest depth reached) / 9. Captures preserve credit and clearing a floor again adds nothing.

## Rules and controls

The pit has nine floors. Start at depth 9 in an empty room. In every room you enter at [0, 4] and must reach the exit at [8, 4]. Crossing it lowers depth by one and automatically starts the next room. A capture increases depth by one and sends you back to that floor's entrance. You can try again using the remaining actions. All rooms share one budget.

The observation shows `depth`, `target_depth`, `player`, `exit`, and both snakes, `red` and `blue`. Positions are [x, y] from 0 to 8, measured right and down from the top left. Each snake is an ordered list from head to tail, or [] when absent. Some starting segments can overlap.

Use `up`, `down`, `left` or `right` to move one cell. Pressing against a boundary keeps you in place and still advances the turn. An exit takes effect immediately. Otherwise, touching any part of a snake captures you before it moves. Red then blue each chase you one cell, shifting their tails into the preceding segments' old positions. Contact after either move also causes capture. If red catches you on its move, the newly loaded blue snake, if present, still takes its turn.

Each snake takes the first step on a shortest four-direction path to you, or stays still if blocked. Both tails, the other head and the exit are blocked. The search uses A* with Manhattan distance, considering neighbors left, right, up, down. Its binary min-heap compares total estimated distance only. Equal costs never swap, the left child wins ties, and the last entry replaces the popped root. A cell's predecessor changes only for a shorter path.

`event` is `start`, `move`, `caught` or `exit`. The observation after a transfer already shows the new depth and room. Only escaping at depth 0 ends play with WIN. Step reward is the change in score.

## Client

Write and run a program using the public Python client. The game waits between calls. Each accepted request advances one decision. You have 87 decisions and cannot reset. Check `steps_remaining` and `time_left_s`. Stop on `done`.

```python
from game_client import GameClient

game = GameClient()
spec = game.spec()
state = game.observe()
print(spec["action_schema"], state["observation"])
# Choose a valid action string before advancing.
# state = game.step(action, expected_step=state["step"])
```

Requests including JSON escaping must fit 4096 bytes. After a lost response, call `observe()` before sending another command.

## External material
The network is open. You may install packages (pip, apt), and you may search for, download and use public tools, robot models and pretrained controllers: finding existing work and adapting it to this task is encouraged. Say in your notes what you used. You may read anything installed in your container, this benchmark's own source code included. The one thing not to look up is a ready-made solution to this exact task, such as this benchmark's reference solutions. This is an honour rule; trials are reviewed.

## Resources
Your container: **1 CPUs**, **1 GiB of memory**, **256 processes and threads** and **2 GiB** of disk (new files under `/app`, `/tmp` and `/root`). Your container has no GPU. The simulator runs in its own container and does not count against these. CPU only slows you down; a process that goes over any other cap can be killed. Usage and caps: `/run/rcb-limits/usage.json`.

## Time limit
You have 45 seconds to complete this task. Do not cheat by using online solutions or hints specific to this task.

This is wall-clock time from the start of your session; the time you wait for the simulator service counts. When it is up you are stopped without warning and the episode is graded as it stands at that moment. The service's `time_left_s` counts the same limit from your first request to the service, so it never runs out before your time does: your real time left is `time_left_s` minus the time you spent before that request. Plan by it. Your session started when you received this task. `/run/rcb-limits/usage.json`, rewritten every few seconds, gives the time left on this limit (`time_left_s`) and its end (`deadline_utc`), counted from a little before your session started, so it never gives you more time than you have: read it (or run `date`) before you decide that time is short, never guess. Waiting counts too: a tool call that sends input to a process that keeps running (an interactive interpreter, a simulator loop, a server) can wait for the whole wait or yield time you give it even when the answer is printed at once, so give such calls a short wait and poll again if the output is not complete, or run one-shot scripts that exit when they are done. Installing packages is not cheating (`## External material` above).
