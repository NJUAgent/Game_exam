# Pingus · panic

Save every penguin with a limited supply of turning and jumping skills.

Reach the rescue quota on one Pingus map. Each penguin that reaches the exit adds 1/quota to your score, capped at 1. Partial rescues count at either budget limit. Your score starts at zero. There is no reset.

## Observations

The observation gives the current frame, limit, width and height in pixels, total population, rescue quota, rescued and lost counts, remaining skills and over flag. The origin is at the top left, with x increasing right and y down. Each birds entry is [id, x, y, direction, activity] for a live penguin. Direction is -1 for left and 1 for right. Penguins arrive over time, walk automatically, turn at walls and may die from falls. Objects lists [type, x, y] for entrances, exits and selected special objects.

Each character in grid covers an 8 by 8 pixel tile, clipped at the map edges. A dot represents open space, # solid terrain, = diggable ground, + bridge, ~ water and ! lava. The grid is approximate. Physics uses the original pixels.

## Actions and feedback

Send an absolute frame number as a string to advance until that frame. Send "FRAME ID SKILL" to advance to FRAME and then assign a skill to penguin ID. You can give more than one assignment at the same frame through separate commands. Use "finish" to run to the end without further assignments. An old timestamp, missing penguin, depleted skill or incompatible job consumes a decision. A rejected assignment leaves inventory unchanged. Check the new observation after every command.

Only listed skills are available. A digger digs down, a miner tunnels diagonally, a climber scales walls, a bridger builds stairs, a blocker turns others away, a jumper leaps, a slider glides, a floater slows a fall and a bomber removes nearby terrain at the cost of one penguin. Play stops when enough penguins escape, the native game ends or the frame limit is reached. An assignment at the final frame has no effect.

## Client

Write and run a program using the public Python client. The game waits between calls. Each accepted request advances one decision. You have 74 decisions and cannot reset. Check `steps_remaining` and `time_left_s`. Stop on `done`.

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
You have 185 seconds to complete this task. Do not cheat by using online solutions or hints specific to this task.

This is wall-clock time from the start of your session; the time you wait for the simulator service counts. When it is up you are stopped without warning and the episode is graded as it stands at that moment. The service's `time_left_s` counts the same limit from your first request to the service, so it never runs out before your time does: your real time left is `time_left_s` minus the time you spent before that request. Plan by it. Your session started when you received this task. `/run/rcb-limits/usage.json`, rewritten every few seconds, gives the time left on this limit (`time_left_s`) and its end (`deadline_utc`), counted from a little before your session started, so it never gives you more time than you have: read it (or run `date`) before you decide that time is short, never guess. Waiting counts too: a tool call that sends input to a process that keeps running (an interactive interpreter, a simulator loop, a server) can wait for the whole wait or yield time you give it even when the answer is printed at once, so give such calls a short wait and poll again if the output is not complete, or run one-shot scripts that exit when they are done. Installing packages is not cheating (`## External material` above).
