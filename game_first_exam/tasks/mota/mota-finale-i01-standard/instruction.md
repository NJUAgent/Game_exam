# Magic Tower 50 · finale

Score 0.8 × (highest floor reached − 1) / 49, plus 0.2 for finishing the true ending alive on floor 50 with the HP category. Returning to lower floors or losing preserves floor credit.

## Rules and controls

Start on floor 1 in pure mode without bonus HP. Use keys of matching colours to open doors, improve your stats with items and shops, and step into enemies to fight. A normal attack deals max(0, attack minus the other side's defence). Special enemies and scripted events can change this. Save HP, revisit earlier floors and check the messages for hints. Story events can temporarily reduce your stats.

Read `floor` (MT plus a number), `hero` (position, direction, HP, attack, defence, gold and items), `grid[y][x]` (0 is empty), `tiles` (legend indexed by tile number as a string), `visited`, `messages`, `menu` and `ending`. Coordinates are zero-based from the top left. The hero overlays the grid. With the monster book, visible enemy types also have base stats. Native dialogue and menu text are Chinese.

- Send one of `up`, `left`, `down`, `right` to walk or interact. Use `turn` to rotate in place. A blocked attempt still costs a decision.
- `move:X:Y` uses the game's direct walk across a reachable clear path on this floor, without crossing locked doors or enemies. Use individual steps to trigger interactions.
- `fly:MTN` tries the native floor transporter to visited floor N when available. `item:ID` activates a usable tool. See the action enum for IDs.
- When `menu` is present, only `choices:I` with an available zero-based index works. `help` opens the in-game panel where index 4 leads to automation options (zero-damage battles, item pickup and hidden walls) and 6 resumes. At the final ranking prompt choose index 0 (生命值). No data is uploaded.
- `accepted` reports command handling. Check the resulting state to determine movement. Out-of-context commands in the enum consume a decision even when ignored.

## Client

Write and run a program using the public Python client. The game waits between calls. Each accepted request advances one decision. You have 1850 decisions and cannot reset. Check `steps_remaining` and `time_left_s`. Stop on `done`.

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
You have 1800 seconds to complete this task. Do not cheat by using online solutions or hints specific to this task.

This is wall-clock time from the start of your session; the time you wait for the simulator service counts. When it is up you are stopped without warning and the episode is graded as it stands at that moment. The service's `time_left_s` counts the same limit from your first request to the service, so it never runs out before your time does: your real time left is `time_left_s` minus the time you spent before that request. Plan by it. Your session started when you received this task. `/run/rcb-limits/usage.json`, rewritten every few seconds, gives the time left on this limit (`time_left_s`) and its end (`deadline_utc`), counted from a little before your session started, so it never gives you more time than you have: read it (or run `date`) before you decide that time is short, never guess. Waiting counts too: a tool call that sends input to a process that keeps running (an interactive interpreter, a simulator loop, a server) can wait for the whole wait or yield time you give it even when the answer is printed at once, so give such calls a short wait and poll again if the output is not complete, or run one-shot scripts that exit when they are done. Installing packages is not cheating (`## External material` above).
