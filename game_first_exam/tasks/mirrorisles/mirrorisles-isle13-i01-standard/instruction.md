# Mirror Isles · isle13

Clear island 13. Cover all 2 targets with no player left off a target. A win scores 1. Any other outcome scores 0.

## Rules and controls

The grid is row-major. Cells may contain more than one symbol. P is a player, r a player reflection, o a goal, _ water, # a wall, . land, ~ a normal crate, * a reflectable crate, c its reflection and = a filled water tile. Move all players together with up, left, down or right. Push one crate or mirror into free space. A crate placed in water forms a bridge. Mirrors must stay on land.

Mirrors face up-left (/), up-right (backslash), down-left (backtick) or down-right (apostrophe). A ray entering from one indicated side leaves on the other and travels the same distance. The swap action transfers reflected players and reflectable crates to their reflections simultaneously. Multiple reflections can create more players. A player reflection in water blocks the swap. There is no undo or reset.

## Client

Write and run a program using the public Python client. The game waits between calls. Each accepted request advances one decision. You have 65 decisions and cannot reset. Check `steps_remaining` and `time_left_s`. Stop on `done`.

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
You have 600 seconds to complete this task. Do not cheat by using online solutions or hints specific to this task.

The wall-clock budget includes service startup, planning, waiting and tool execution. At the cutoff, the live episode is sealed and graded as it stands. The client's `time_left_s` reports seconds left, capped by the session monitor's conservative deadline in `/run/rcb-limits/usage.json`. Harbor enforces the cutoff even if you have not called the client yet. Waiting counts too: a tool call that sends input to a process that keeps running (an interactive interpreter, a simulator loop, a server) can wait for the whole wait or yield time you give it even when the answer is printed at once, so give such calls a short wait and poll again if the output is not complete, or run one-shot scripts that exit when they are done. Installing packages is not cheating (`## External material` above).
