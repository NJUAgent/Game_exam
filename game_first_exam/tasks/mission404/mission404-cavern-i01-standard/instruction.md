# 404 Mission · cavern

Recover 4 underwater cards in one dive without hitting a mine or running out of oxygen. You have 110 actions. Recovering cards earns half the score in equal shares. Completing the mission earns the remaining half. Progress survives a loss or budget limit. You have one attempt.

## Rules and controls

Pilot the submarine using `up`, `down`, `left`, `right`, or `wait`. Prefix a direction with `space+` to also hold the engine key. A command advances up to 20 native frames at 60 Hz, stopping on 40 pixels of travel or mission end. Wall checks use the next cell in the movement direction from the nearest grid coordinate. Contact with a mine ends the mission. The environment pauses between actions.

Cells measure 40 pixels. `x` and `y` are the submarine position in pixels, increasing right and down. `sonar` contains 15 rows of 19 characters. `origin` gives the [x,y] position of its top-left tile in pixels. Water is `.`, walls are `#`, mines are `X`, oxygen bubbles are `O`, extra engine charges are `E`. The global locator `cards` lists remaining [x,y] positions in pixels separately. A distance below 40 pixels collects an item. A distance below 33.34 pixels triggers a mine.

Oxygen starts at 15, drops by one approximately every two simulated seconds, and expires on the next decrement after zero. Bubbles add three units. Speed is 2 pixels per frame or 4 while boosted. The engine charges in ten simulated seconds and stays active for five after use. `ready`, `boosting` and `charges` show its state. `frame` counts simulated frames. `total` is the initial card count and `moves_left` is the remaining action budget. `outcome` is active, won or lost. Stop when the client's `done` flag is true.

## Client

Write and run a program using the public Python client. The game waits between calls. Each accepted request advances one decision. You cannot reset. Check `steps_remaining` and `time_left_s`. Stop on `done`.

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
You have 100 seconds to complete this task. Do not cheat by using online solutions or hints specific to this task.

The wall-clock budget includes service startup, planning, waiting and tool execution. At the cutoff, the live episode is sealed and graded as it stands. The client's `time_left_s` reports seconds left, capped by the session monitor's conservative deadline in `/run/rcb-limits/usage.json`. Harbor enforces the cutoff even if you have not called the client yet. Waiting counts too: a tool call that sends input to a process that keeps running (an interactive interpreter, a simulator loop, a server) can wait for the whole wait or yield time you give it even when the answer is printed at once, so give such calls a short wait and poll again if the output is not complete, or run one-shot scripts that exit when they are done. Installing packages is not cheating (`## External material` above).
