# Fish Fillets NG · Authored rooms · narrows

This room uses the Fish Fillets NG engine and a custom layout. The grid shows the collision cells. You can move either fish, undo and redo. Saving, loading and restarting are unavailable.

Escort both fish through a succession of tight shafts and falling obstacles.

Get the small and big fish safely out through an open boundary. Each fish out of the room in the final state earns 0.5. The game ends when both have escaped or a fish dies. Escaped fish still count after a death or a budget limit. There is no reset.

## Observations

Grid rows run top to bottom and columns left to right. A dot is water, # is a fixed wall, s is the three-cell small fish and b is the four-by-two big fish. Each capital letter marks one movable object. The weights dictionary lists item_light and item_heavy for the objects in the room. The small and big arrays each give three flags in order, escaped, alive and facing left. A flag is 1 for yes or 0 for no. The solved flag confirms both escapes and solvable becomes 0 on death. A solvable value of 1 does not rule out a dead end.

## Actions and feedback

Use u, d, l or r to move the small fish up, down, left or right. Use U, D, L or R for the big fish. A horizontal command opposite the current facing turns the fish in place. Otherwise one command attempts one cell of translation. A fish pushed against a wall or its companion cannot move through it. Each command costs one decision. The moved flag is 1 for an accepted move, including a turn.

Send `undo` to return to the previous native checkpoint or `redo` to restore the next one. The game groups stretches of ordinary swimming, so one undo can rewind several moves. A new move after undo discards the redo branch. If no such checkpoint exists, the board stays put and moved is 0. Undo and redo each cost one decision, even when unavailable. Neither restores time or decisions. Undoing an escape removes its 0.5 points until the fish escapes again. You cannot undo after the episode ends.

Only the big fish can move heavy cargo. Either fish can push light objects into free space. Unsupported objects fall. A falling object that lands on a fish can kill it. Each observation comes after gravity and exit movement have settled. Swim beyond an open edge with enough clearance to leave.

## Client

Write and run a program using the public Python client. The game waits between calls. Each accepted request advances one decision. You have 124 decisions and cannot reset. Check `steps_remaining` and `time_left_s`. Stop on `done`.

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
You have 55 seconds to complete this task. Do not cheat by using online solutions or hints specific to this task.

The wall-clock budget includes service startup, planning, waiting and tool execution. At the cutoff, the live episode is sealed and graded as it stands. The client's `time_left_s` reports seconds left, capped by the session monitor's conservative deadline in `/run/rcb-limits/usage.json`. Harbor enforces the cutoff even if you have not called the client yet. Waiting counts too: a tool call that sends input to a process that keeps running (an interactive interpreter, a simulator loop, a server) can wait for the whole wait or yield time you give it even when the answer is printed at once, so give such calls a short wait and poll again if the output is not complete, or run one-shot scripts that exit when they are done. Installing packages is not cheating (`## External material` above).
