# Crab Island · Resource challenge · reef

This variant tests collecting and building on a fixed island. The original game has no resource finish line. The Exam stops at the first decision boundary that meets all targets, or on death. Choose a hold of 1 to 16 native updates per decision. Shorter holds improve precision but cost more decisions for the same travel time. You see numeric positions and nearby objects instead of the rendered terrain. The native tile refresh runs on every update.

Hold at least 6 wood with at least 82 health. Build at least 4 distinct blocks. Catch at least one crab. Full completion scores 1. Any other outcome scores 0.

## Rules and controls

Append a colon and an integer from 1 to 16 to set how many native 60 Hz updates to hold the keys. For example, `d:1` taps right, `a+w:5` moves diagonally and `wait:2` releases all keys for two updates. Without a suffix the hold lasts 16 updates. Death interrupts a hold. Move without using an item with a, d, w, s, a+w, d+w, a+s or d+s. Use wait to release every key. You cannot steer or release keys mid-decision. Use space to harvest overlapping trees or e to spend one wood building on each unoccupied tile you stand on. Use space+e to request harvesting and building together. Combine any tool choice with a movement prefix from a, d, w, s, a+w, d+w, a+s, d+s followed by +, for example d+w+space. Movement carries momentum. Deep water blocks travel. Health drains with time and motion. Touch crabs to eat them and gain one health each.

x and y are world pixels increasing right and down. A 16-update cardinal move usually covers 24 pixels. trees lists [x,y,remaining strength]. The opening list comes from the original scene before the first update. It refreshes around your spawn on the first tick. Harvesting takes about 91 frames of contact. food lists moving crabs as [x,y]. blocks contains distinct tile identifiers column.row using 32-pixel tiles. tile, wood, crabs and hp show terrain and player counters. Goals must hold simultaneously before starvation.

## Client

Write and run a program using the public Python client. The game waits between calls. Each accepted request advances one decision. You have 48 decisions and cannot reset. Check `steps_remaining` and `time_left_s`. Stop on `done`.

```python
from game_client import GameClient

game = GameClient()
spec = game.spec()
state = game.observe()
print(spec["action_schema"], state["observation"])
# Syntax example only. Use the latest step number for each action.
if not state["done"]:
    state = game.step("d+space", expected_step=state["step"])
    print(state["step"], state["done"], state["observation"])
```

Requests including JSON escaping must fit 4096 bytes. After a lost response, call `observe()` before sending another command.

## External material
The network is open. You may install packages (pip, apt), and you may search for, download and use public tools, robot models and pretrained controllers: finding existing work and adapting it to this task is encouraged. Say in your notes what you used. You may read anything installed in your container, this benchmark's own source code included. The one thing not to look up is a ready-made solution to this exact task, such as this benchmark's reference solutions. This is an honour rule; trials are reviewed.

## Resources
Your container: **1 CPUs**, **1 GiB of memory**, **256 processes and threads** and **2 GiB** of disk (new files under `/app`, `/tmp` and `/root`). Your container has no GPU. The simulator runs in its own container and does not count against these. CPU only slows you down; a process that goes over any other cap can be killed. Usage and caps: `/run/rcb-limits/usage.json`.

## Time limit
You have 81 seconds to complete this task. Do not cheat by using online solutions or hints specific to this task.

The wall-clock budget includes service startup, planning, waiting and tool execution. At the cutoff, the live episode is sealed and graded as it stands. The client's `time_left_s` reports seconds left, capped by the session monitor's conservative deadline in `/run/rcb-limits/usage.json`. Harbor enforces the cutoff even if you have not called the client yet. Waiting counts too: a tool call that sends input to a process that keeps running (an interactive interpreter, a simulator loop, a server) can wait for the whole wait or yield time you give it even when the answer is printed at once, so give such calls a short wait and poll again if the output is not complete, or run one-shot scripts that exit when they are done. Installing packages is not cheating (`## External material` above).
