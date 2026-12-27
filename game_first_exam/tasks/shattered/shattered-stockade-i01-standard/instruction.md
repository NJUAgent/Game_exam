# Shattered Pixel Dungeon · Single-floor expeditions · stockade

Guide a fresh Warrior through one generated floor. The game runs its normal turn order, including enemy actions, combat, hunger and floor effects. The exam ends at extraction, death or a public limit. There is no prior campaign inventory.

Collect loot at 2 distinct floor locations and reach the down stairs on floor 7.

Reach the down stairs alive after collecting from at least the required number of distinct loose pile locations. A successful extraction earns 1. Otherwise the score is 0.3 times the fraction of the quota collected, capped at 0.3. With a zero quota the only points are for extraction. Death, a time limit or a decision limit preserves partial credit. You cannot reset.

## Observations

The grid runs top to bottom, with zero-based column x and row y. The terrain shows the last view of each seen cell. The current position is given separately. `?` means unknown, `#` blocked, `.` open ground, `+` a door, `<` the entrance and `>` the down stairs. A visible active trap is `!`. Hidden traps can still trigger. A loose pile is `*`. Visible hostile creatures are `M` and other visible creatures are `N`. Creatures cover terrain symbols while in view.

You see the floor depth, hp, max_hp, hunger status, rooted flag, elapsed game turns, quota, taken and stairs. The pack lists the displayed names of the first items taken at distinct locations. It records progress even if the item is lost later. Unidentified potions and scrolls keep their in-game names.

## Actions and feedback

Use N, NE, E, SE, S, SW, W or NW for an adjacent move. North decreases y and east increases x. A direction toward a visible enemy attempts a melee attack. Walls, neutral creatures and pits block movement. Ordinary doors open on entry. You can walk onto traps. If rooted, you can wait for the effect to wear off.

Send `take` on a loose pile to attempt the native pickup. A cell can earn credit only once. Send `search` to check for hidden features or `wait` to rest for one turn. This single-floor exam omits jumping into pits, campaign transitions, chests, shopping, equipment changes and item use. Visiting the down stairs before meeting the quota lets you continue exploring.

Every accepted command costs one decision. A blocked move or an empty pickup may spend no game time. A normal move takes one turn, an intentional search takes two and some effects force extra turns. The game resolves automatic actions before the next observation. Monitor hp and stop on done.

## Client

Write and run a program using the public Python client. The game waits between calls. Each accepted request advances one decision. You have 35 decisions and cannot reset. Check `steps_remaining` and `time_left_s`. Stop on `done`.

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
You have 80 seconds to complete this task. Do not cheat by using online solutions or hints specific to this task.

The wall-clock budget includes service startup, planning, waiting and tool execution. At the cutoff, the live episode is sealed and graded as it stands. The client's `time_left_s` reports seconds left, capped by the session monitor's conservative deadline in `/run/rcb-limits/usage.json`. Harbor enforces the cutoff even if you have not called the client yet. Waiting counts too: a tool call that sends input to a process that keeps running (an interactive interpreter, a simulator loop, a server) can wait for the whole wait or yield time you give it even when the answer is printed at once, so give such calls a short wait and poll again if the output is not complete, or run one-shot scripts that exit when they are done. Installing packages is not cheating (`## External material` above).
