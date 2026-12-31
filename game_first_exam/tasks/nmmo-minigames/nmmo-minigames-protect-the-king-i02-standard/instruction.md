# Neural MMO: protect-the-king

Win Protect the King. The first member of each team is its leader. Leader death eliminates the entire team. Protect your leader and eliminate opposing leaders.

## Rules

- One coding agent controls team 1: players #1–#8. Team tasks share the controlled members' observations and controller memory.
- Submit actions through the client. One accepted submission advances every player and NPC by one tick. Reads and thinking do not advance the world.
- Maximum 1024 ticks; no reset or undo. Keep your main controller under `/app/output/`.
- Score is 1 if your controlled player/team is in the native winners, otherwise 0. Native reward is separate from this win score.

## Client

```python
import json
from game_client import GameClient
client = GameClient()
spec = client.spec()       # controlled IDs, team membership, actions, column definitions
obs = client.observe()    # no world tick is consumed
print(spec)
print(obs)
if not obs['done']:
    # Syntax example: omitted players/actions wait. All players act simultaneously.
    obs = client.step(json.dumps({"1": {}}), expected_step=obs['step'])
```

## Observations

`obs['observation']['players']` maps currently alive controlled IDs (strings) to
`native` observations and native task progress. `alive_player_ids` lists your living
members. Each native observation provides the player's local 15x15 tiles, visible
entities, task embedding, action-target masks, and system-dependent inventory,
market and team communication fields. Use `spec['columns']` for table columns.
The controller does not receive the global audit view or enemies' private observations.
`spec['world']` declares map dimensions and the public center goal coordinate;
the map's full tile layout remains hidden. Team leaders are the first IDs in
`spec['teams']`. `spec['world']` also gives the game's hold/survival thresholds.

## Actions and feedback

Submit a JSON object mapping alive controlled ID strings to native action objects.
Only submit actions listed by `spec['actions']`; the active game disables some systems.
Native actions include Move, Attack, Use, Destroy, Give, GiveGold, Sell, Buy and Comm
when enabled. Each action requires exactly its declared arguments. Parameter integers
index the submitting player's current observation rows, not global entity IDs.
Move directions are 0 north, 1 south, 2 east, 3 west, 4 stay. Attack styles are
0 melee, 1 range, 2 mage. The current masks identify available targets.
An empty outer object waits for all controlled players. Do not submit dead IDs.
Malformed actions are rejected without advancing. Native invalid-target/no-op behavior
is retained. `done` indicates native game completion, total controlled-team elimination,
or the horizon/budget. A death flag in the racing game can be followed by resurrection.

## External material
Internet access is allowed for documentation and libraries. Do not access other
running tasks, hidden simulator state, or reference solutions.

## Resources
Your container: **2 CPUs**, **2 GiB of memory**, **256 processes and threads** and **4 GiB** of disk (new files under `/app`, `/tmp` and `/root`). Your container has no GPU. The simulator runs in its own container and does not count against these. CPU only slows you down; a process that goes over any other cap can be killed. Usage and caps: `/run/rcb-limits/usage.json`.

## Time limit
You have 1200 seconds to complete this task. Do not cheat by using online solutions or hints specific to this task.

The wall-clock budget includes service startup, planning, waiting and tool execution. At the cutoff, the live episode is sealed and graded as it stands. The client's `time_left_s` reports seconds left, capped by the session monitor's conservative deadline in `/run/rcb-limits/usage.json`. Harbor enforces the cutoff even if you have not called the client yet. Waiting counts too: a tool call that sends input to a process that keeps running (an interactive interpreter, a simulator loop, a server) can wait for the whole wait or yield time you give it even when the answer is printed at once, so give such calls a short wait and poll again if the output is not complete, or run one-shot scripts that exit when they are done. Installing packages is not cheating (`## External material` above).
