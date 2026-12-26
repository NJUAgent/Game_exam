# Duel Ladder field manual

Use this reference for Solo, paired matches and practice. From the development shell run `grep -n '^## ' /app/manual.md` or `grep -in 'queue' /app/manual.md`. The controller itself receives only the view and feedback. Read the catalogs during development.

```python
import json
from pathlib import Path
catalog = json.loads(Path("/app/catalog.json").read_text())
tools = json.loads(Path("/app/tools.json").read_text())
print(catalog["units"]["worker"])
print(next(t for t in tools if t["name"] == "train"))
```

## Elimination and clocks

You start with one town center, one house, six workers and one light cavalry unit. Your population is 7/21 at tier 1. Food and wood start at 250 each (base 200 plus the catalog's 50), gold and stone at zero. Both sides play on a 96 by 96 meadow map.

A side is eliminated when it owns no town center and no production building. Production buildings are `barracks`, `archery_range`, `stables`, `siege_workshop` and `castle`. Unfinished sites count. Remaining soldiers, houses, towers and economic buildings alone cannot prevent elimination.

A side with a town center is also eliminated if it has no units of any kind, under 50 food, no units queued and no research in progress on the map. In this version even opposing research delays that check. The opponent's research may be hidden. Both causes count as destruction. Normal victory checks occur every game second. `resign` immediately concedes the match.

| Clock | What advances it |
|---|---|
| Development | Wall time includes reading, coding, waiting and practice. See `status()["remaining_s"]`. |
| Practice budget | Each new run spends its simulated ticks, minimum one. An identical request ID replay spends nothing extra. |
| Match | Ten ticks per game second. The program acts at 0, 2, 4, … game seconds. No match runs in the background while editing. |

The 1,500-second cutoff arrives before the catalog's internal 1,800-second timer. Resource totals, kills and army value never decide a cutoff. Native termination on tick 15,000 counts first. The practice `winner` is the native team number or null. A mutual destruction may produce a native tiebreak number. It always scores zero in Solo and a draw in paired competition. Practice does not return the full official end classification.

## Map, visibility and IDs

- Read `map.start` for your starting tile. Each `map.starts` entry has `player`, `rel` and `xy`. Use `rel === "enemy"` for either seat. Starts remain public even after a building is destroyed.
- Coordinates are tiles, `[x,y]`, increasing right and down from zero. `map.grid` is an array of 16 strings of length 16. Each character summarizes 6 by 6 tiles. `?` means insufficient exploration, `.` mostly open, `f` forest, `~` water and `#` cliff. Individual tiles and building space can differ from the summary. `map.explored_pct` tracks exploration.
- `units` groups your military units by type and vicinity. `n` is the count, `xy` the group center, `act` the most common order and `ids` a string of IDs or ranges. Workers are counted in `workers`. Scouts appear separately in `scouts` with integer `id`. These groups can change at every observation.
- `buildings` gives individually listed buildings and all sites. `xy` is the top left tile. Completed minor structures such as houses and farms are counted in `minor_buildings` as `{type,n}`. View `hp` is a percentage, including for groups. Catalog `hp` is a base health value.
- `enemy_units` shows currently visible groups. `enemy_buildings` includes remembered structures. When `vis` is false, `seen_ago` measures game seconds since sighting and current health is unknown. `enemy_minor_buildings` aggregates other known buildings by type and owner. Absence from view does not prove destruction.
- For an entity target use a single integer ID from a currently listed building, unit group or seen caravan as appropriate. A group range is a unit selector, not an individual target. A resource cluster ID labels a region. Use its `xy` for locations. Use `building_id` only for a building listed as yours.

## Workers, resources and delivery

`res` holds spendable food, wood, stone and gold. `workers.n` includes idle workers, gatherers, builders and other jobs. `idle_ids` and `stuck_ids` may appear. `stuck` tracks recent path failures. Automatic assignment can skip these workers for a minute.

`resource_clusters` lists up to four known clusters per resource, nearest first. Each has `res`, `xy`, `amt` remaining, distance `d` from the original town, `id` and `camp` indicating a nearby suitable drop-off. Workers walk, gather, carry up to 10 initially, then deposit. The base rates in `gather_rate_per_s` exclude travel. `income_per_min` estimates deliveries from recent samples.

- `gather` needs `resource` and either `worker_ids` or a positive `count`. Count means workers to reassign. It skips builders, stuck workers and workers already on that resource. Idle workers have priority. Optional `from` filters the current job (resource name or `idle`). Optional `near` is a tile pair.
- A town center accepts all four resources. See `buildings[type].drop_off` for camps and mills. Farms supply renewable food. When a source runs out, workers look for another source of that resource.
- Without a rally, new workers try to balance assignments. Automatic assignment considers gold and stone once a mining camp is built. Manual gathering can use explored, reachable deposits earlier.
- `set_rally` takes `building_id` and `xy`. New units move there. A worker rally on a resource tile assigns gathering. Use `xy:null` to clear it.

## Buildings, population and queues

`build` needs `building_type` and `near`, a tile pair or known entity ID. Use `worker_ids:"auto"` or a worker selection. Placement searches nearby explored, reachable clear ground up to 14 tiles from the anchor. Most buildings require free margins. A `wall` or `gate` can use `to` for a line of up to 14 candidate tiles, skipping invalid sites. Towers have tier limits of 3, 5 and 7, with at least six tiles between your own towers.

Resources are charged on placement. Builders travel and then work. Catalog `secs` is base work time. More workers can accelerate construction. If `build` exists, even at zero, the building is unfinished. On completion the field disappears and a minor building may move to the summary. Check `events` and counts. Builders can resume gathering, work a new farm or collect near a new drop-off.

`train` takes `building_id`, `unit_type` and optional `count` (1–10). Use a completed building of the unit's `at` type and satisfy `tier` and any `needs_tech`. The queue holds eight units per building. Each accepted unit immediately spends its cost and reserves its population. Completed houses add six capacity each. `pop.used` includes queued units, `pop.cap` is current capacity and `pop.max` is 150.

**Acceptance can be partial.** A request for ten workers with 250 food can queue only five. The response can still be `{ok:true}`. The grouped queue `["workerx5"]` means five workers, even though the array length is one. `next_in` counts seconds to the next completion. An empty queue can omit both fields. Compare `res`, `pop`, queue counts, live units and events across observations.

## Tiers, research and effects

`advance_tier` uses a completed town center with a free research slot. See `catalog.json` under `tiers` for costs and seconds. The tier 2 requirement on `buildings.town_center` applies to new construction. Your initial town center works at tier 1. Check `advancing.to` and `advancing.eta` until `tier` changes.

`research` takes `tech` and optionally `building_id`. The catalog's `techs` table gives the site, tier, cost, seconds and prerequisite. Payment is immediate. A building can research one item at a time while continuing its training queue. Inspect its `research` countdown and your completed `techs`. The table below gives the effect of each level.

| Technology | Effect per listed level |
|---|---|
| `wood_axe`, `wood_axe_2` | Wood gathering +25% |
| `plough`, `plough_2` | Farm gathering +30%, berries +15% |
| `mining_1`, `mining_2` | Gold and stone gathering +20% |
| `carry_1`, `carry_2` | Worker capacity +5 |
| `melee_attack_1`, `melee_attack_2` | Infantry and cavalry attack +15% |
| `ranged_attack_1`, `ranged_attack_2` | Ranged unit and attacking building attack +15% |
| `melee_armour_1`, `melee_armour_2` | Infantry and cavalry melee armour +1 |
| `pierce_armour_1`, `pierce_armour_2` | Infantry, cavalry and worker pierce armour +1 |
| `fletching` | Ranged units and attacking buildings gain one tile of range |
| `masonry` | Building health +20% |
| `bloodlines` | Cavalry health +20% |
| `blackpowder` | Enables mortar training |
| `field_medicine_1` | Healing rate +50% |
| `field_medicine_2` | Healing rate +25%, range +2 tiles |
| `siege_craft` | Siege attack +20% |
| `trade_charter` | Market fee drops from 15% to 10% |

## Units, movement and combat

Use `units` with an ID array, a range string such as `"12-14,17"`, `"army"`, `"type:<unit_type>"` or a named group. `army` excludes workers and scouts. `group` takes `name` and `units`, saving the selected members. Reusing a name replaces its members. Use up to 12 groups and 1–16 letters, digits, underscores or hyphens per name. Avoid reserved selector names.

- `move` sends units to `to` without stopping to fight en route. `attack_move` with a tile `target` engages enemies along the way. With an enemy ID it directs an attack on that entity. Idle soldiers can engage nearby enemies. Mixed formations travel at the speed of the slowest member. New orders can replace current movement.
- `scout` takes a single friendly `unit_id` and optional `xy`. Omitting the location requests exploration. The command and the scout unit type are separate concepts.
- Read `units[type]` in the catalog for attack, health, damage class, armour, range in tiles, speed in tiles per second, sight, target restrictions and special effects. `bonus_pct_vs` uses 100 as the normal multiplier, so 400 means four times base damage before armour. Each applicable armour point scales damage by 0.9. See `counters` for interactions. Some units have minimum range, setup, healing or splash rules.

## Standing orders and resource conflicts

At most eight standing orders are checked every five ticks. Inspect `standing_orders` objects for their IDs and counters. `cancel_standing` removes an `id` or `"all"`. Cancelling stops future orders. Existing training and construction continue.

| Order | Trigger and feedback |
|---|---|
| `auto_train` | Select `unit_type` and optionally `building_id`. Without a building, use every eligible completed building. With no limits, refill to two. `keep_queue` targets total queue length (1–8). `until_count` counts live plus queued units of that type. `queued_since_set` counts cumulative purchases. |
| `auto_build_houses` | Starts houses near a town center when remaining capacity including pending houses falls to `margin` or less (1–30, default 5). Use `on:false` to stop. |
| `attack_wave` | Sends idle group members when at least `min_army` fighters are ready (default 10). Healers can follow but do not count. One wave order at a time, at least ten seconds between launches. Target a tile pair or `"enemy_base"`. This special string only works here. |

These orders may consume resources between callbacks. A failed one-time purchase is never saved or retried for you. Check current resources and existing commitments before issuing another order.

## Trade, weather and neutral units

A completed market enables `trade` between different `sell` and `buy` resources. Give a whole `amount` of 10–1,000 or `"all"` up to 1,000. Read `market.sell100[sell][buy]` for the current return on 100 units. Trades pay a fee and change your prices, which drift back over time.

`weather` gives the current effect, seconds remaining and next kind. Changes can affect travel, sight and gathering for both sides. `caravans.seen` lists visible traders. Soldiers require an explicit target to attack one. A kill pays 140 gold. Escorts within 4.5 tiles at arrival share 90 gold. See `caravans.rule`.

There are no allies or ships here. `tribute`, `board` and `unload` are unavailable. `note` can store short text in `obs.note`. `say` is logged but messages do not reach the other controller in this format. Neither is required.

## Diagnostics and retrying requests

Return a JSON array of flat command objects with `cmd` and exact argument names. Use finite numbers in ±1e9, numeric arrays up to 256 entries and strings up to 1,024 characters without ten consecutive digits. No nested objects or unknown keys. Check each tool's tighter limits.

| Signal | Meaning and next check |
|---|---|
| `feedback` | Empty at the start. Then one result per attempted command in order, up to 24, optionally followed by `{dropped:n}`. Remember the previous batch in module state to match results. |
| `invalid` | The entry failed validation. Check spelling, types, coordinates and exposed IDs. Later valid commands can still execute. |
| `obs.results` and `obs.events` | Optional, at most 12 each for the recent window. Results can add error messages. Preflight rejections and drops appear only in feedback. Events can include training, building and research completions. |
| `insufficient_resources`, `queue_full`, `pop_cap` | Recheck balances, queue contents and capacity after earlier commands. No rollback. |
| `no_site`, `no_workers`, `no_node` | Check explored space, worker filters, stuck workers and discovered resources. |
| `not_built`, `tier_too_low`, `requires`, `busy` | Inspect construction progress, tier, prerequisites and current research. |
| `faults` | A number in this practice list identifies a seat with a program failure. Inspect your module and output limits. The trace may be empty. |

`practice(seed, bot="idle", seat=1, limit=15000, paired=False)` runs one complete simulation up to the requested limit. Read the returned `final` for the last view. Trace entries hold `tick`, `obs` before acting and `feedback` produced at that tick. Consecutive samples may skip decisions. Official games do not send traces back to you.

`practice` and `submit` read `/app/output/controller.js` by default. Both take optional `path` and `request_id`. Supply an ID of 1–64 letters, digits, underscores or hyphens to retry safely. An identical retry returns the cached response, including its old budget. Call `status()` for current values. Changing an argument or file requires a fresh ID. A rejected request can raise `ValueError`. Check the accepted hash before finishing.
