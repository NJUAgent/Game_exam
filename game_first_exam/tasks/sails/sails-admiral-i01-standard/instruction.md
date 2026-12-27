# Sails · admiral

Meet the first loan deadline with at least 10000 cash. Reaching the balance early is insufficient. Keep it until the collector arrives.

Earn 1 when all conditions hold together at the end of a decision. Otherwise earn 0. The episode stops on success, at the first loan decision or at the decision or time limit. Each exam counts equally in the benchmark.

## Voyage

You start with 2000 cash, no cargo and 900 seconds on the ship clock. Sail between islands, avoid the shore, and use the local trade menus. Prices, available goods, ports, encounters and collisions come from the game. You may have to sail on to find a port. Your first loan is due as the displayed countdown reaches zero. The game checks for 10000 cash before collecting the debt. This exam ends no later than that check.

Send a string such as `w:60` to press keys, hold for 60 animation frames and release. One decision accepts one to six lowercase letters from `wasdeq` or `idle` followed by a colon and 1 to 300 frames. Repeated letters have no extra effect. Use `wd:15` to turn while accelerating. `idle:1800` is also available for waiting. The game runs at 60 frames per simulated second during commands and waits between calls. Dialogues and trade menus pause the ship clock. The real time budget keeps running.

- At sea, `w` accelerates, `a` turns left and `d` turns right. Turning has inertia. Follow the arrow to an island. Approach a port until the trade prompt appears, then press `e`.
- In a menu, `w` and `s` move the selection. Use `d` to raise or `a` to lower a quantity by one per press. Holding a key does not repeat the adjustment. Positive quantities buy, negative quantities sell. Press `e` to confirm. Stock, cargo and cash constrain orders. A purchase must leave positive cash.
- Press `q` to close a shop or dismiss a message when prompted. For encounters with choices, select with `w` or `s` and confirm with `e`. Give opening messages a moment to appear. A short press such as `q:2` works for an open message.

## Observation

The client gives structured readings of the game. `text` shows current menu or prompt lines and `highlights` identifies the selected row. `paused` marks a modal screen. `heading` is clockwise in radians from north. `bearing` is the arrow angle when visible. `island` and `ports` give visible centers relative to the ship in pixels, right and down positive. An absent direction or center is null. Distant market inventories are hidden.

`cash` is your balance, `cargo` maps goods to units, and `bought` and `sold` count confirmed nonzero orders, regardless of quantity. `visits` counts different shops opened. `islands` counts different islands on which you opened a shop. Each shop and each island counts once. `frames` includes time in menus. `remaining` is ship time in seconds and `debt` is null until the loan check, then true for sufficient cash and false otherwise.

## Client

Write and run a program using the public Python client. The game waits between calls. Each accepted request advances one decision. You have 900 decisions and cannot reset. Check `steps_remaining` and `time_left_s`. Stop on `done`.

```python
from game_client import GameClient

game = GameClient()
spec = game.spec()
state = game.observe()
print(spec["action_schema"], state["observation"])
# Syntax example only. Use the latest step number for each action.
if not state["done"]:
    state = game.step("idle:120", expected_step=state["step"])
    print(state["step"], state["done"], state["observation"])
```

Requests including JSON escaping must fit 4096 bytes. After a lost response, call `observe()` before sending another command.

## External material
The network is open. You may install packages (pip, apt), and you may search for, download and use public tools, robot models and pretrained controllers: finding existing work and adapting it to this task is encouraged. Say in your notes what you used. You may read anything installed in your container, this benchmark's own source code included. The one thing not to look up is a ready-made solution to this exact task, such as this benchmark's reference solutions. This is an honour rule; trials are reviewed.

## Resources
Your container: **1 CPUs**, **1 GiB of memory**, **256 processes and threads** and **2 GiB** of disk (new files under `/app`, `/tmp` and `/root`). Your container has no GPU. The simulator runs in its own container and does not count against these. CPU only slows you down; a process that goes over any other cap can be killed. Usage and caps: `/run/rcb-limits/usage.json`.

## Time limit
You have 600 seconds to complete this task. Do not cheat by using online solutions or hints specific to this task.

The wall-clock budget includes service startup, planning, waiting and tool execution. At the cutoff, the live episode is sealed and graded as it stands. The client's `time_left_s` reports seconds left, capped by the session monitor's conservative deadline in `/run/rcb-limits/usage.json`. Harbor enforces the cutoff even if you have not called the client yet. Waiting counts too: a tool call that sends input to a process that keeps running (an interactive interpreter, a simulator loop, a server) can wait for the whole wait or yield time you give it even when the answer is printed at once, so give such calls a short wait and poll again if the output is not complete, or run one-shot scripts that exit when they are done. Installing packages is not cheating (`## External material` above).
