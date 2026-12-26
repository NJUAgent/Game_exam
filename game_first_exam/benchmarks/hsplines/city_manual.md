# Hallucinating Splines · City manual

Use the task instructions for your term, command limit and wall clock. This reference applies to both cities. Reading it does not advance the game.

| Question | Section |
|---|---|
| Which command can I send? | 1 Commands |
| Where will it fit and what will it cost? | 2 Map and construction |
| Why did only part of the work succeed? | 3 Feedback |
| Why is a zone disconnected? | 4 Power and transport |
| Why is growth slow? | 5 Zoning and demand |
| Where did the money go? | 6 Finance and time |
| How do I interpret population, score and trends? | 7 Metrics and history |

## 1 Commands

Send one string per call. Use lowercase words, single spaces and decimal integers without leading zeros. Uppercase names below are placeholders. Omit the brackets around optional flags.

| Command | Meaning |
|---|---|
| `place TOOL X Y [FLAGS]` | Place one tool at its anchor. See §2 for sizes and §3 for flags. |
| `batch TOOL X Y [FLAGS];TOOL X Y [FLAGS]` | 1–50 placements in order. Omit `place` inside the batch. No spaces around semicolons. |
| `line TOOL X1 Y1 X2 Y2` | Draw from start to end, including both endpoints. |
| `rect TOOL X Y WIDTH HEIGHT` | Draw the outline from the upper left. Width 1–120, height 1–100. |
| `tax RATE` | Set the tax rate to 0–20 percent. |
| `budget FIRE POLICE ROAD` | Set funding for each service to 0–100 percent in that order. |
| `advance N` | Simulate 1–24 months, at most the time left. Play ends at the deadline. |

Only `road`, `rail` and `wire` work with `line` and `rect`. Neither accepts flags. Each batch, line or rectangle costs one command regardless of tile count.

Use `state = game.step(command, expected_step=state["step"])`. Refresh `city` and `stats` from each response. `game.status()` returns just `step` and `done`. After an uncertain response, compare the current step, map and funds before repeating work. In this manual, `city = state["observation"]` and `stats = city["stats"]`.

## 2 Map and construction

`city_tools.tiles(city)` decodes `city["map"]` (base64, little-endian unsigned 16-bit IDs) into a flat tuple. Read `grid[y * 120 + x]` with x increasing right from 0 to 119 and y down from 0 to 99. Refresh the grid after construction or simulation.

For a single tile, use its own coordinates. A multi-tile building anchored at `(x, y)` starts at `(x-1, y-1)`. A 4×4 footprint therefore ends at `(x+2, y+2)`, inclusive. The entire footprint must fit.

| Tool | Footprint | Clear-land cost | Function |
|---|---|---:|---|
| `residential`, `commercial`, `industrial` | 3×3 | 100 each | Housing, shops and offices, factories |
| `fire`, `police` | 3×3 | 500 each | Fire and police stations |
| `coal`, `nuclear` | 4×4 | 3,000 / 5,000 | Power plants |
| `port`, `stadium` | 4×4 | 3,000 / 5,000 | Industrial and residential demand support |
| `airport` | 6×6 | 10,000 | Commercial demand support |
| `wire`, `road`, `rail` | 1×1 | 5 / 10 / 20 | Power and transport links |
| `park` | 1×1 | 10 | Park tree or fountain |
| `bulldozer` | Target tile or building | Varies | Demolition can affect a whole building or leave rubble |

`city_tools.buildable(city, tool, limit=200)` samples in-bounds anchors covering only clear land or trees. Use `limit=None` for all such anchors. They can overlap. The helper does not reserve sites, check funds or guarantee placement.

**Common tile IDs.** Crossings and animations may have distinct IDs. A single building occupies several tiles.

| IDs | Meaning |
|---|---|
| 0, 2–20, 21–39, 40–43, 44–47 | Ground, water and banks, trees, park woods, rubble |
| 64–207, 208–222, 224–238 | Road family, power lines, rail family |
| 77–78, 221–222, 237–238 | Road–wire, rail–wire, road–rail crossings |
| 240–404, 405–422, 423–611, 612–692 | Housing, hospitals/churches, commerce, industry |
| 693–708, 709–744, 745–760 | Port, airport, coal plant |
| 761–769, 770–778, 779–810, 811–826 | Fire station, police station, stadium, nuclear plant |

## 3 Feedback

Read `city["feedback"]` after each action. An accepted command can fail in the game. Costs and map changes already incurred remain in effect.

**Placement.** Check `success`, `cost` and optional `reason`. Reasons include `needs_bulldoze`, `insufficient_funds` and `placement_failed`. Check the entire footprint, terrain and balance. Combine any subset of `brp` once each in that order.

1. `b` attempts to clear eligible trees or rubble. Clearing can cost money even if placement subsequently fails.
2. The game attempts the main placement. Only a successful placement triggers the remaining helpers.
3. `r` attempts a road connection. With no network, this can be a short road stub.
4. `p` attempts a power connection. It does not build a power plant.

Helper charges count toward the cost. A successful placement can still have an entry in `auto_actions` with `failed: true`. For example, `no_powered_tile_reachable` means the helper found no reachable power source. The building remains in place.

**Batch.** Inspect each attempted item in `results` as for a single placement. A failed helper alone does not halt the batch. The first failed main placement stops it. Both `attempted` and `completed` count attempts, including that failure. Use `succeeded`, `failed`, `skipped` and `total_cost` to reconcile what changed.

**Lines and rectangles.** The game keeps trying tiles after a failure. Lines run from the first endpoint to the second. `success` means at least one tile was placed. Compare `tiles_placed`, `tiles_attempted` and `cost`, then check the map for gaps. A one-tile-wide or one-tile-high outline can attempt a tile twice. An out-of-bounds rectangle fails with `reason="outside_map"` and zero cost.

## 4 Power and transport

Power spreads from coal and nuclear plants through connected conductive tiles, including wires. Capacity is finite and depends on the network served. A nuclear plant supplies more power than a coal plant. Ordinary roads do not conduct electricity. A compatible road–wire crossing carries both traffic and power.

Traffic checks the tiles just outside the four edges of a 3×3 zone for road or rail access. Housing generates trips to commerce, commerce to industry and industry to housing. A nearby road alone does not guarantee a route. Diagonal contact alone connects neither traffic nor power, even if every tile in a line was placed.

Some water tiles (IDs 2–4) allow an extension from an adjacent compatible segment. Direction matters. Water crossings cost 50 per road tile, 100 per rail tile or 25 per wire tile. The rest of the water and bank range is not uniformly buildable.

Census counts can lag behind construction. After advancing, compare `poweredZoneCount` and `unpoweredZoneCount` in `stats["census"]`. `stats["isPowered"]` means at least one zone is powered. Tile IDs alone do not report live power.

## 5 Zoning and demand

Placing a zone reserves land. Houses, shops and factories develop or decline as time passes. Housing supplies residents and commercial and industrial zones supply jobs. Access, power, land value, pollution and demand affect development. A successful placement does not guarantee growth.

`stats["demand"]` gives a signal for each sector. Positive favors expansion, negative indicates oversupply and zero does not prevent placement. These values are not building counts.

The city periodically checks the following conditions. Above the listed threshold, a missing facility caps positive demand at zero for that sector. The threshold is a census count, not a limit on total population or construction.

| Demand key | Count in `stats["census"]` | Missing facility |
|---|---|---|
| `residential` | `resPop > 500` | stadium |
| `commercial` | `comPop > 100` | airport |
| `industrial` | `indPop > 70` | port |

## 6 Finance and time

`stats["funds"]` is the current balance. Construction and policy changes are immediate. `tax` and `budget` return empty feedback. Read `taxRate`, `firePercent`, `policePercent` and `roadPercent` from `stats["budget"]`. Initially tax is 7% and all three services are at 100%.

- **Annual settlement.** Every 12 months the city assesses tax revenue and maintenance. Tax depends on population, land value and the tax rate. Higher taxes can increase receipts but discourage growth. If taxable population rounds to zero, settlement is skipped even if displayed population is positive.
- **Service costs.** Full annual maintenance uses `floor(0.7 * (roadTotal + 2 * railTotal))` from the census plus 100 per police or fire station. Lower funding can reduce service quality. With limited money, allocation prioritizes transport, then fire, then police. Funding percentages can change at settlement.
- **Cash flow.** `stats["budget"]["cashFlow"]` reports revenue minus full maintenance needs, or zero if settlement was skipped. Actual spending can differ. Compare balances to measure the change in cash.

`stats["year"]` and `stats["month"]` (0–11) show the date. Use `city["months_remaining"]` for the deadline and `city["feedback"]["months_advanced"]` immediately after an advance. If the ending balance is zero, the whole actual interval counts toward `city["zero_funds_months"]`. A positive ending balance resets it. Bankruptcy at 12 or more takes precedence over completion. Always stop on `state["done"]`, including a normal finish when `city_ended` in the feedback is false.

## 7 Metrics and history

**Population.** `stats["population"]` equals `20 * (resPop + 8 * (comPop + indPop))` using the public census. All three sectors contribute.

**City score.** `stats["score"]` ranges from 0 to 1000. Assessments consider crime, pollution, housing costs, taxes, traffic, unemployment and fires. Growth, power coverage, service funding, demand caps and severe oversupply also affect the result. For a city with taxable population, the game averages the new assessment with the previous score and rounds the result. Scores can stay unchanged between assessments. `stats["evaluation"]["problems"]` lists reported concerns without assigning point values. An undeveloped city can finish at 500. Remaining cash earns no separate bonus.

**History.** `city["history"]` is a dictionary of six series with 120 slots each, latest first. One sample is added every 10 months. Unused slots are zero. For example, `city["history"]["residential"][:3]` reads the three newest slots.

| Series | Stored value |
|---|---|
| `residential` | `resPop // 8` |
| `commercial`, `industrial` | `comPop`, `indPop` |
| `crime`, `pollution` | Smoothed indicators |
| `money` | `floor(cashFlow / 20) + 128`, clipped to 0–255 |

A money sample of 128 can mean zero cash flow. Use current stats for actual funds, population and score. If sampling and settlement coincide, sampling comes first.
