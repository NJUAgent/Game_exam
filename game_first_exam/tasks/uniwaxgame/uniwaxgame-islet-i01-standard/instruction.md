# Uniwax · islet

Win island 6. Take the key and then reach a seal before the Shadow. Trapping the Shadow also wins. Full completion scores 1. Any other outcome scores 0.

## Rules and controls

Start on the native card screen just before this island. Your local save starts with no hearts or earlier purchases. Select one of the three offers with `pick1`, `pick2` or `pick3`. The game carries the card into the island alongside its starter. The ordinary one-heart charge applies only if a heart is available. The Exam stops at the island result. Stars and hearts do not add points.

- `q,r` moves to a free adjacent hex. Coordinates start at zero. The offsets are (1,0), (1,-1), (0,-1), (-1,0), (-1,1) and (0,1). Increasing q moves right and increasing r moves down-right.
- Use `iID,q,r` for a targeted item. Item 1 jumps two hexes in a straight line. Item 12 jumps one to three. Items 3 and 4 place a barrier, 5 removes an adjacent wall and 6 creates a sealing circle.
- Use `iID` for a tool that needs no target. Item 2 teleports, 8 attracts a gem, 9 copies the key, 13 grants a shield and 14 steals an item. Read the current `items` and `moves` after each action.
- `wait` yields a turn to the Shadow. After each ordinary turn the game resolves its response, which can change obstacles or steal a key.
- `undo` invokes the native B key. It rolls back the previous turn, the Shadow's response and any spent item. It cannot rewind time, the random stream, the card choice or a finished game.

Each action consumes one decision. A command unavailable in this phase leaves play unchanged. At the card screen read `offered` and `balance`. During play `moves` lists movement and item choices and any available undo. You can also wait. The board reports player, visible Shadow, key, seals, gems, hearts, barriers and possession of the key. Temporary barriers and circles carry remaining durations. Fog hides hex contents beyond distance three on islands 10–12. The Shadow stays hidden on island 11 and disappears beyond distance two on island 12. A null position can mean the object is hidden. The game pauses between decisions while the wall clock runs.

## Client

Write and run a program using the public Python client. The game waits between calls while the clock runs. Each accepted request advances one decision. You have 21 decisions and cannot reset. Check `steps_remaining` and `time_left_s`. Stop on `done`.

```python
from game_client import GameClient

game = GameClient()
spec = game.spec()
state = game.observe()
print(spec["action_schema"], state["observation"])
# Syntax example only. Use the latest step number for each action.
if not state["done"]:
    state = game.step("pick1", expected_step=state["step"])
    print(state["step"], state["done"], state["observation"])
```

Requests including JSON escaping must fit 4096 bytes. After a lost response, call `observe()` before sending another command.

## External material
The network is open. You may install packages (pip, apt), and you may search for, download and use public tools, robot models and pretrained controllers: finding existing work and adapting it to this task is encouraged. Say in your notes what you used. You may read anything installed in your container, this benchmark's own source code included. The one thing not to look up is a ready-made solution to this exact task, such as this benchmark's reference solutions. This is an honour rule; trials are reviewed.

## Resources
Your container: **1 CPUs**, **1 GiB of memory**, **256 processes and threads** and **2 GiB** of disk (new files under `/app`, `/tmp` and `/root`). Your container has no GPU. The simulator runs in its own container and does not count against these. CPU only slows you down; a process that goes over any other cap can be killed. Usage and caps: `/run/rcb-limits/usage.json`.

## Time limit
You have 185 seconds to complete this task. Do not cheat by using online solutions or hints specific to this task.

The wall-clock budget includes service startup, planning, waiting and tool execution. At the cutoff, the live episode is sealed and graded as it stands. The client's `time_left_s` reports seconds left, capped by the session monitor's conservative deadline in `/run/rcb-limits/usage.json`. Harbor enforces the cutoff even if you have not called the client yet. Waiting counts too: a tool call that sends input to a process that keeps running (an interactive interpreter, a simulator loop, a server) can wait for the whole wait or yield time you give it even when the answer is printed at once, so give such calls a short wait and poll again if the output is not complete, or run one-shot scripts that exit when they are done. Installing packages is not cheating (`## External material` above).
