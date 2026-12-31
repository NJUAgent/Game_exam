# Neural MMO 2.0: exploration

Reach a Chebyshev distance of 16 tiles from your spawn position. The native DistanceTraveled task measures displacement, not path length. Your score is its maximum progress during the episode, from 0 to 1. Completing the goal does not stop the world; death or tick 128 ends the episode. You control player 1 in a world with 63 scripted melee players and native NPCs.
Terrain, food/water, combat, progression, inventory, professions, equipment, exchange and communication are enabled.

## Rules

- Write and execute a program using GameClient; one program can make many calls. Observations return to your program; print the parts you need to inspect.
- Each accepted action advances the entire world by one tick. Thinking and reading do not advance it.
- No reset or undo. At most 128 actions; death ends your episode. An unfinished episode keeps its achieved score.
- Keep your main control script in `/app/output/`. Scoring uses the live game; no separate answer file is required.

## Client

```python
import json
from game_client import GameClient
client = GameClient()
spec = client.spec()  # actions: action names, argument names, exclusive upper index bounds; columns: array field indices
obs = client.observe()  # step, done, steps_remaining, observation
print(spec)
print(obs)
if not obs['done']:
    # Syntax example: Move Direction 4 = stay. Omit actions to do nothing for those action types.
    obs = client.step(json.dumps({"Move": {"Direction": 4}}), expected_step=obs['step'])
    print(obs)
```

## Observations

`observation.native` is the native player-1 observation. `AgentId` and `CurrentTick` identify the seat and tick.
`Tile` is the 15 by 15 local tile window flattened into 225 rows, with absolute row/column and material ID.
`Entity` contains up to 100 visible entities; `Inventory` up to 12 owned items; `Market` up to 1024 publicly listed items.
Arrays are padded with zeros; use `spec.columns` for column names and indices. Row increases south, column east.
Terrain IDs: 0 void, 1 water, 2 grass, 3 scrub, 4 foliage, 5 stone; resources are ore 7, tree 9, crystal 11, herb 13, fish 15.
IDs 6, 8, 10, 12 and 14 are their depleted forms.
`Task` is the native zero task embedding; the objective is described above.
`ActionTargets` supplies native argument masks. `observation.task` contains native completion and maximum progress;
`native_return` is accumulated native reward and `alive` indicates whether your player remains alive.
No full map, other players' private observations or world RNG is supplied.

## Actions and feedback

Pass a JSON object **encoded as a string** to `step`. Available types are Move, Attack, Use, Destroy,
Give, GiveGold, Sell, Buy and Comm. Consult `spec.actions` for each required argument and index range.
Movement Direction: 0 north, 1 south, 2 east, 3 west, 4 stay. Attack Style: 0 melee, 1 range, 2 mage.
Target, InventoryItem and MarketItem select rows of the current Entity, Inventory and Market arrays, not entity/item IDs.
Price index 0 means 1 gold, through index 98 meaning 99 gold; Comm Token indices are 0 through 49.
Use all required arguments for each action you include; omitted action types are native no-ops. `{}` waits one tick.
Malformed/unknown/out-of-range actions are rejected without advancing. Native invalid targets, blocked moves and
unsatisfied conditions retain the engine's ignore/no-op behavior; masks are guidance and acceptance is not proof of success.
Actions execute in the engine's priority order. Food/water depletion, harvesting, combat and NPCs follow native rules.
`observation.native_return` is accumulated native reward; consecutive differences give each tick's native reward.
`done` means stop calling step: your player died, tick 128 was reached,
or the outer budget ended. After a lost response, observe the current step before sending another action.

## External material
The network is open. You may install packages and consult public engine documentation and source. Solve the task yourself; do not download reference trajectories or trained policies for this task.

## Resources
Your container: **2 CPUs**, **2 GiB of memory**, **256 processes and threads** and **4 GiB** of disk (new files under `/app`, `/tmp` and `/root`). Your container has no GPU. The simulator runs in its own container and does not count against these. CPU only slows you down; a process that goes over any other cap can be killed. Usage and caps: `/run/rcb-limits/usage.json`.

## Time limit
You have 1200 seconds to complete this task. Do not cheat by using online solutions or hints specific to this task.

The wall-clock budget includes service startup, planning, waiting and tool execution. At the cutoff, the live episode is sealed and graded as it stands. The client's `time_left_s` reports seconds left, capped by the session monitor's conservative deadline in `/run/rcb-limits/usage.json`. Harbor enforces the cutoff even if you have not called the client yet. Waiting counts too: a tool call that sends input to a process that keeps running (an interactive interpreter, a simulator loop, a server) can wait for the whole wait or yield time you give it even when the answer is printed at once, so give such calls a short wait and poll again if the output is not complete, or run one-shot scripts that exit when they are done. Installing packages is not cheating (`## External material` above).
