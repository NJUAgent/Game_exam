# Curling Simulator · rolls

Earn bronze on hit-roll-01 and gold on hit-roll-02. Each drill allows up to 9 attempts. You have 18 actions. The two shots are graded independently by the best medal earned across retries. No medal, bronze, silver and gold are worth 0, 1, 2 and 4 points. Each drill earns half the ratio of its points to its goal, capped at half the task score. Progress is retained at the limit.

## Rules and controls

A new delivery always starts from the original setup. Reaching the required medal or exhausting a drill's attempts advances automatically. Unused attempts do not carry over. The episode ends after both drills or a public limit.

Send one string per delivery containing three decimal integers separated by single spaces, for example `0 500 1` (syntax only). The first is the lateral broom position in millimetres from -2200 to 2200. The second is charge from 500 to 10000, in units of 0.0001. Initial speed is `preset * (0.6 + 0.75 * charge / 10000)` in metres per second. The final integer is the handle, 1 for curl toward positive x or -1 for negative x. No sweeping. One action simulates the entire shot.

`sheet` contains the current drill ID, `event`, `goal`, `preset`, starting stones, target and native medal thresholds. Positions use metres, x positive to the right and y increasing down the sheet. The centre of the house is (0, tee). The hog and back lines are given as y coordinates. The house radius is `house`. The delivered stone is red, the opposing team is yel. The stone radius is 0.145 m.

A lower native metric is better. Draws reward distance to the target. Guards must finish between the hog line and the near edge of the house. Freezes must also finish touching the first setup stone. Takeouts reward removing all opposing stones and staying in play near the target. A peel must remove an opponent and roll the delivered stone out. Hit-and-roll requires removing an opponent and finishing near the target.

`last` is null before the first delivery, then reports the previous drill ID, metric, medal, summary note, contact flag `touch`, short delivery flag `hogged`, sampled path and final stones (delivered stone first). A removed stone is out of play. `drill` starts at 1. `attempts_left` applies to the current drill. `score` ranges from zero to one. Always check `done` before sending another action.

## Client

Write and run a program using the public Python client. The game waits between calls. Each accepted request advances one decision. You have 42 decisions and cannot reset. Check `steps_remaining` and `time_left_s`. Stop on `done`.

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
You have 85 seconds to complete this task. Do not cheat by using online solutions or hints specific to this task.

This is wall-clock time from the start of your session; the time you wait for the simulator service counts. When it is up you are stopped without warning and the episode is graded as it stands at that moment. The service's `time_left_s` counts the same limit from your first request to the service, so it never runs out before your time does: your real time left is `time_left_s` minus the time you spent before that request. Plan by it. Your session started when you received this task. `/run/rcb-limits/usage.json`, rewritten every few seconds, gives the time left on this limit (`time_left_s`) and its end (`deadline_utc`), counted from a little before your session started, so it never gives you more time than you have: read it (or run `date`) before you decide that time is short, never guess. Waiting counts too: a tool call that sends input to a process that keeps running (an interactive interpreter, a simulator loop, a server) can wait for the whole wait or yield time you give it even when the answer is printed at once, so give such calls a short wait and poll again if the output is not complete, or run one-shot scripts that exit when they are done. Installing packages is not cheating (`## External material` above).
