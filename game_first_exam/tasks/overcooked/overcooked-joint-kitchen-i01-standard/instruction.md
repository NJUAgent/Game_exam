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
You may install packages you need (pip, apt), and you may read anything installed in your container, the simulator's and this benchmark's own source code included. Please solve the task yourself: do not search the web for, or download, a ready-made solution to it, such as published or reference solutions, recorded demonstrations, or policies trained for it. This is an honour rule; trials are reviewed. The network reaches your model's API and the package registries (PyPI, Debian / Ubuntu archives) only.

## Resources
Your container: **1 CPUs**, **1 GiB of memory**, **256 processes and threads** and **2 GiB** of disk (new files under `/app`, `/tmp` and `/root`). Your container has no GPU. The simulator runs in its own container and does not count against these. CPU only slows you down; a process that goes over any other cap can be killed. Usage and caps: `/run/rcb-limits/usage.json`.

## Time limit
You have 600 seconds to complete this task. Do not cheat by using online solutions or hints specific to this task.

This is wall-clock time from the start of your session; the time you wait for the simulator service counts. When it is up you are stopped without warning and the episode is graded as it stands at that moment. The service's `time_left_s` counts the same limit from your first request to the service, so it never runs out before your time does: your real time left is `time_left_s` minus the time you spent before that request. Plan by it. Your session started when you received this task. `/run/rcb-limits/usage.json`, rewritten every few seconds, gives the time left on this limit (`time_left_s`) and its end (`deadline_utc`), counted from a little before your session started, so it never gives you more time than you have: read it (or run `date`) before you decide that time is short, never guess. Waiting counts too: a tool call that sends input to a process that keeps running (an interactive interpreter, a simulator loop, a server) can wait for the whole wait or yield time you give it even when the answer is printed at once, so give such calls a short wait and poll again if the output is not complete, or run one-shot scripts that exit when they are done. Installing packages is not cheating (`## External material` above).
