# Inkline Town · settlers

Govern island 42 for the entire 45-minute term. Average six annual scores. Each year awards up to 25 points for 50 residents, 20 for 15 fed homes, 15 for 35 approval, 20 for village rank and 20 for a cumulative number of completed crown deliveries equal to the year number. Each component scales proportionally from zero to its cap. Approval earns nothing in an empty town. A partial year counts in proportion to time elapsed while the town remains in play. A lost town keeps only completed years. Unplayed years contribute zero.

## Rules and controls

You are the mayor on a small, rich island at the start of a 45-minute term. Each decision advances 10 game seconds. Six years of 450 seconds each span the full term. The game pauses while you plan. Bankruptcy, revolt, abandonment or dismissal can end play early. Protect homes and factories with firewatch stations. Winters can strain food stocks.

## Map

Coordinates are absolute integers from 0 to 63. Add `origin` = [left, top] to column and row indices in `rows`. Increasing x goes right and increasing y goes down. Spaces are open sea. Build on grass `.` or trees `*` (cleared automatically). Only inland water `~` supplies fisheries. Rocks are stone `S` or ore `O`. Fields are `%`, parks `+`, ruins `!`, dirt roads `#`, paving `=`, the town hall `H`, other buildings `B` and building sites `b`. Homes show their tier `1`, `2`, `3`, construction `h` or closure `x`.

The 3-by-3 hall starts at (30,30) with a road ring. Carriers take supplies from storage to construction sites, including homes. Build beside a road connected to the ring. Only shared sides count. A home needs one plank delivered and takes 2.4 seconds to rise after delivery. People settle gradually, one every 3 seconds per home, up to four per fed cottage. Hall walkers distribute food and cloth via roads. Extra markets add coverage. Workers travel at most 15 road cells to jobs. Settlers can fill skilled jobs at reduced speed. Dense industry lowers housing appeal.

## Commands

Use lowercase words and single spaces. Examples show syntax.

- `homes X Y`, `road X Y`, `pave X Y` affect one cell. Append an axis and count from 1 to 20 to drag in the positive direction. For example, `road 35 27 y 4` covers (35,27) through (35,30). Strokes skip blocked cells, stop at the grid edge and can run out of funds. Each home costs 15 coins and one plank, a dirt road 2 coins and paving 3 coins and one stone.
- `build KIND X Y` uses the top left cell of a square. Most buildings are 2 by 2. Farm, sheep, warehouse and hospital are 3 by 3. Sites can fail to finish if supplies cannot reach them. Check `notices`, `rows` and `buildings` after each action. A valid command still takes time if the town refuses the edit.
- `remove X Y`, `pause X Y`, `resume X Y`, `upgrade X Y` act on a site. Park ground uses `lawn`, `flowers`, `path` or `square` with the same arguments as a road. Add `lamp X Y`, `fountain X Y` or `statue X Y` to park cells.
- `tax settlers RATE` or `tax citizens RATE` sets an integer percentage from 50 to 200. High taxes reduce occupancy and approval. `reserve N` sets a common stock goal from 0 to 200. `trade GOOD MODE N` sets a standing order for one key from `stock`. Use `buy` up to the reserve, `sell` above it or `none` to stop. N limits units per 10-second collection from 0 to 12. Purchased goods do not count as production.
- `wait` advances time without an edit. `deliver` fills the open crown order from storage. The first request can arrive at 270 seconds if you produce a durable good.

## Production and promotion

Buildings draw goods through carriers. Local resources must be within the stated radius of the footprint, including diagonals. Keep space beside farms for planting. A water cell needs 40 seconds after each catch. Give fisheries plenty of lake frontage. The table gives starting construction costs in coins, planks, stone and tools.

| KIND | Cost | Unlock | Function |
|---|---|---|---|
| fishery | 60/3/0/0 | start | water within 2, produces fish |
| smokehouse | 90/4/1/0 | 20 residents | fish to smoked |
| lumberjack | 50/2/0/0 | start | trees within 4 to wood |
| sawmill | 100/2/2/0 | start | wood to planks |
| quarry | 80/4/0/0 | start | stone within 3 |
| farm | 120/4/0/0 | 60 residents | plants fields within 2 for wheat |
| mill | 150/6/2/1 | 60 residents | wheat to flour |
| bakery | 150/4/4/1 | 60 residents | flour to two bread |
| sheep | 100/4/0/0 | 40 residents | wool |
| weaver | 150/4/2/1 | 40 residents | wool to cloth |
| chapel | 200/6/6/0 | 40 residents | faith and appeal |
| market | 120/6/2/0 | start | food and cloth distribution |

Other kinds are `warehouse`, `granary`, `forester`, `mine`, `smithy`, `carpenter`, `firewatch`, `healer`, `hospital`, `watchhouse` and `builder`.

A cottage can rise to a citizens' home with bread, cloth, faith, local appeal of at least 5, 35 coins, 4 planks and 2 stone. Parks, chapels and paving improve appeal. To rise from hamlet (rank 0) to village (rank 1), hold at least 60 residents, 10% citizens, nonnegative approval and treasury, and 30 coins per minute of smoothed net income for 120 uninterrupted game seconds.

## Observation and scoring

Read `target` for the current year’s ceilings and `years` for completed annual reports. Residents equal `census.settlers` plus `census.citizens`. Needs in `census` count homes currently supplied. `made` reports local output per minute, initially null and estimated at 30–50 seconds. After 60 seconds the report covers the most recent minute. `stock` counts goods in storage. `orders` counts completed crown deliveries and `crown` shows any open order with seconds left. `ledger` reports the latest taxes, trade, upkeep and administration per minute. `approval` moves toward `outlook` over time.

Each `houses` row gives [x, y, map symbol, residents, needs, appeal]. Needs use F for food, B for bread, C for cloth, R for faith, T for furniture and dashes for missing needs. Each `buildings` row gives [kind, x, y, size, status, assigned staff, staff needed, inventory, upgrade level]. `status` at the top level is PLAY, WIN, OVER or LOSS. The current score is `development` on a 0–1 scale. Rewards are changes in this score. Only 1 counts as full success. Stop when the client reports `done`, including time and step limits.

## Client

Write and run a program using the public Python client. The game waits between calls. Each accepted request advances one decision. You have 270 decisions and cannot reset. Check `steps_remaining` and `time_left_s`. Stop on `done`.

```python
from game_client import GameClient

game = GameClient()
spec = game.spec()
state = game.observe()
print(spec["action_schema"], state["observation"])
# Syntax example only. Use the latest step number for each action.
if not state["done"]:
    state = game.step("homes 30 28 x 3", expected_step=state["step"])
    print(state["step"], state["done"], state["observation"])
```

Requests including JSON escaping must fit 4096 bytes. After a lost response, call `observe()` before sending another command.

## External material
The network is open. You may install packages (pip, apt), and you may search for, download and use public tools, robot models and pretrained controllers: finding existing work and adapting it to this task is encouraged. Say in your notes what you used. You may read anything installed in your container, this benchmark's own source code included. The one thing not to look up is a ready-made solution to this exact task, such as this benchmark's reference solutions. This is an honour rule; trials are reviewed.

## Resources
Your container: **1 CPUs**, **1 GiB of memory**, **256 processes and threads** and **2 GiB** of disk (new files under `/app`, `/tmp` and `/root`). Your container has no GPU. The simulator runs in its own container and does not count against these. CPU only slows you down; a process that goes over any other cap can be killed. Usage and caps: `/run/rcb-limits/usage.json`.

## Time limit
You have 360 seconds to complete this task. Do not cheat by using online solutions or hints specific to this task.

This is wall-clock time from the start of your session; the time you wait for the simulator service counts. When it is up you are stopped without warning and the episode is graded as it stands at that moment. The service's `time_left_s` counts the same limit from your first request to the service, so it never runs out before your time does: your real time left is `time_left_s` minus the time you spent before that request. Plan by it. Your session started when you received this task. `/run/rcb-limits/usage.json`, rewritten every few seconds, gives the time left on this limit (`time_left_s`) and its end (`deadline_utc`), counted from a little before your session started, so it never gives you more time than you have: read it (or run `date`) before you decide that time is short, never guess. Waiting counts too: a tool call that sends input to a process that keeps running (an interactive interpreter, a simulator loop, a server) can wait for the whole wait or yield time you give it even when the answer is printed at once, so give such calls a short wait and poll again if the output is not complete, or run one-shot scripts that exit when they are done. Installing packages is not cheating (`## External material` above).
