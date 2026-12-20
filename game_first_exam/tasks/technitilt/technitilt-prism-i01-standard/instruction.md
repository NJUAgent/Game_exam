# Technicolor Tilt · prism

Start on table 1 and maximize boss defeats and native points in one five-boss run.

Defeat up to five consecutive bosses in one run. Each boss defeated earns 12 points. Native points earn another 40 × min(points / 50,000, 1). The normalized score is the sum divided by 100. Full credit requires all five bosses and at least 50,000 native points. A loss or budget stop retains credit based on the final state.

## Rules and controls

Tables alternate after each boss. Every action holds a control for 15 frames (0.25 seconds). Use launch to charge a ball, then release with idle. Tap left, right or both to raise flippers, idle to release. During aim, release the active flipper to fire. During pick wait with idle until armed, then choose pick0, pick1 or pick2 by offer index. Upgrades persist across bosses. The game ends on native win or loss, or at the budget limit.

The observation shows phase, points, coreBalls, zero-based boss rank, hp, charge power, balls as [x,y,vx,vy,role], flipper angles, offers and armed status. The play area spans 360 by 640, x right and y down. Flipper pivots are near y=532. Bosses defeated equal rank plus one during transition and win, otherwise rank. Points can fall when balls drain. Winning the last battle awards 1000 native points per remaining core ball.

## Client

Write and run a program using the public Python client. The game waits between calls. Each accepted request advances one decision. You have 1250 decisions and cannot reset. Check `steps_remaining` and `time_left_s`. Stop on `done`.

```python
from game_client import GameClient

game = GameClient()
spec = game.spec()
state = game.observe()
print(spec["action_schema"], state["observation"])
# Syntax example only. Use the latest step number for each action.
if not state["done"]:
    state = game.step("launch", expected_step=state["step"])
    print(state["step"], state["done"], state["observation"])
```

Requests including JSON escaping must fit 4096 bytes. After a lost response, call `observe()` before sending another command.

## External material
The network is open. You may install packages (pip, apt), and you may search for, download and use public tools, robot models and pretrained controllers: finding existing work and adapting it to this task is encouraged. Say in your notes what you used. You may read anything installed in your container, this benchmark's own source code included. The one thing not to look up is a ready-made solution to this exact task, such as this benchmark's reference solutions. This is an honour rule; trials are reviewed.

## Resources
Your container: **1 CPUs**, **1 GiB of memory**, **256 processes and threads** and **2 GiB** of disk (new files under `/app`, `/tmp` and `/root`). Your container has no GPU. The simulator runs in its own container and does not count against these. CPU only slows you down; a process that goes over any other cap can be killed. Usage and caps: `/run/rcb-limits/usage.json`.

## Time limit
You have 300 seconds to complete this task. Do not cheat by using online solutions or hints specific to this task.

This is wall-clock time from the start of your session; the time you wait for the simulator service counts. When it is up you are stopped without warning and the episode is graded as it stands at that moment. The service's `time_left_s` counts the same limit from your first request to the service, so it never runs out before your time does: your real time left is `time_left_s` minus the time you spent before that request. Plan by it. Your session started when you received this task. `/run/rcb-limits/usage.json`, rewritten every few seconds, gives the time left on this limit (`time_left_s`) and its end (`deadline_utc`), counted from a little before your session started, so it never gives you more time than you have: read it (or run `date`) before you decide that time is short, never guess. Waiting counts too: a tool call that sends input to a process that keeps running (an interactive interpreter, a simulator loop, a server) can wait for the whole wait or yield time you give it even when the answer is printed at once, so give such calls a short wait and poll again if the output is not complete, or run one-shot scripts that exit when they are done. Installing packages is not cheating (`## External material` above).
