# Deliver onion soups

Deliver at least two onion soups to the serving station within 200 game steps. You control both chefs. Send both actions as one comma-separated string in chef 0, chef 1 order.

## Rules

Use the program you write to play a single episode. There is no reset. Each successful delivery scores 20 game points. The episode passes when you deliver at least two soups within the limits. The kitchen continues until the 200-step horizon unless time runs out. No file submission is required.

## Client

```python
from game_client import GameClient
game = GameClient()
spec = game.spec()
obs = game.observe()
print(spec["terrain"])
print(obs["observation"])
# Example syntax for one step:
# obs = game.step("wait,wait", expected_step=obs["step"])
```

A step returns the next observation, its step number and `done`. Stop sending actions after `done`. Your program can call `observe()` whenever it needs the current state. The game advances only when an action is accepted.

## Observations

The terrain is a list of row strings. Coordinates are [x, y], with x increasing right and y increasing down. A space is floor, X is counter, O is onion dispenser, D is dish dispenser, P is pot, and S is serving station. Each chef record gives position, orientation and held object. Objects on tiles include their position and name. Soup objects also include ingredients and cooking state. The observation includes the current delivery count.

## Actions

Actions are `north`, `south`, `east`, `west`, `wait` and `interact`. A directional action turns the chef and attempts to move one tile. Interact affects the tile the chef faces. Put three onions into a pot and start cooking by interacting with the filled pot while empty-handed. Pick up cooked soup using an empty dish, then interact with the serving station while holding it.

## External material
The network is open. You may install packages and use public tools or general game-playing methods. Say in your notes what you used. Do not look up a ready-made solution, seed, map or action sequence for this exact task, including reference solutions. Obtain the game state only through the documented service endpoints.

## Resources
Your container: **1 CPUs**, **1 GiB of memory**, **256 processes and threads** and **2 GiB** of disk (new files under `/app`, `/tmp` and `/root`). Your container has no GPU. The simulator runs in its own container and does not count against these. CPU only slows you down; a process that goes over any other cap can be killed. Usage and caps: `/run/rcb-limits/usage.json`.

## Time limit
You have 600 seconds to complete this task. Do not cheat by using online solutions or hints specific to this task.

The wall-clock budget includes service startup, planning, waiting and tool execution. At the cutoff, the live episode is sealed and graded as it stands. The client's `time_left_s` reports seconds left, capped by the session monitor's conservative deadline in `/run/rcb-limits/usage.json`. Harbor enforces the cutoff even if you have not called the client yet. Waiting counts too: a tool call that sends input to a process that keeps running (an interactive interpreter, a simulator loop, a server) can wait for the whole wait or yield time you give it even when the answer is printed at once, so give such calls a short wait and poll again if the output is not complete, or run one-shot scripts that exit when they are done. Installing packages is not cheating (`## External material` above).
