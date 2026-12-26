# RTS Arena · Duel Ladder

**Task.** Write an autonomous JavaScript controller for one side of a two-player strategy game. Practice on the ten public seeds, call `submit()` and verify the hash. The last accepted program plays every official match. Editing a file alone never submits it.

Read `/app/manual.md` for game mechanics, technology effects and troubleshooting. Run `grep -n '^## ' /app/manual.md` to find a section. Reading costs wall time only. See `/app/tools.json` for arguments and `/app/catalog.json` for costs and prerequisites.

## Rules

- Start at tier 1 with a town center, house, six workers, light cavalry, 250 food and 250 wood. Workers deliver resources. Build on explored ground, train units in finished buildings and issue movement or combat orders. Units keep working between decisions.
- A side loses when it has no `town_center` and none of `barracks`, `archery_range`, `stables`, `siege_workshop` or `castle`. Construction sites count. Economic elimination also counts as destruction (see “Elimination” in the manual). Wonder, shrine and sudden death are off.
- The match stops at native termination or **1,500 game seconds** (15,000 ticks). Last-tick finishes count. No score tiebreak. This deadline overrides the catalog's 1,800 seconds.
- Replay any of ten practice seeds. Practice scores never count. Official games use different seeds and have no reset, model calls or cross-game memory. Resignation ends the game immediately.

## Scoring

Solo plays four games against `idle` (L0) and eight against `rush`, `boom`, `turtle` and `towers` (L3), split evenly between seats. Maximize **⅓ × L0 win rate + ⅔ × L3 win rate**. Each destruction win adds 1/12. Cutoff, mutual destruction, resignation and program failure earn zero for that game. Equal scores share rank. Without an accepted submission you score zero and receive no rank. Completion means all 12 games ran without program faults, regardless of wins.

Optional head-to-head uses both sealed programs on eight maps with swapped seats (16 games). Compare win counts, preserving ties. Cutoff and mutual destruction draw. A single fault or resignation awards the opponent a win. Double faults award neither side a win.

## Client (`/app/game_client.py`)

Save a self-contained UTF-8 ES module at `/app/output/controller.js` (≤256 KiB). Use the named function below. QuickJS allows 64 MiB heap, 200 ms CPU to initialize, 20 ms CPU per decision and 65,536 bytes of synchronous JSON output per decision. No imports, files, network, `Date` or `Math.random`.

```js
export function decide(obs, feedback) {
  const tc = obs.buildings.find(b => b.type === "town_center")
  if (obs.t === 0 && tc)
    return [{cmd:"train", building_id:tc.id, unit_type:"worker", count:1}]
  return []
}
```

Run Python in `/app`. Save your code first, then uncomment the practice and submission calls below. Check the receipt before time runs out.

```python
from game_client import status, practice, submit

s = status()  # Read only
print(s["seeds"], s["opponents"], s["ticks_left"], s["remaining_s"], s["submitted"])

# r = practice(s["seeds"][0], bot="idle", seat=1, limit=140, request_id="try1")  # up to 140 ticks
# print(r["faults"], r["ticks"])
# if not r["faults"] and len(r["trace"]) >= 2:
#     a, b = r["trace"][:2]
#     print(a["obs"]["workers"]["n"], a["feedback"])  # 6, order accepted
#     print(b["obs"]["buildings"])  # at 2 s, workerx1 with 10 s left
#     print(r["final"]["workers"]["n"])  # 7 at 14 s
# receipt = submit(request_id="entry1")  # replaces the official candidate
# print(receipt["sha256"] == status()["submitted"])
```

Practice costs actual ticks (minimum one), up to 450,000 total. Set `limit` from 1 to the smaller of 15,000 and `ticks_left` (default 15,000). Practice and submission share 500 successful requests. After a lost response retry the same ID, arguments and code. Use fresh IDs for changes. Rejections preserve your entry.

### Observations

`obs.t` is game seconds. `you` and `team` are 1 or 2. Inspect `res`, `pop`, `tier`, `workers`, `units` and `buildings` in the practice JSON. Tile pairs `[x,y]` range from 0 to 95, right and down from the top left. Both starts are public. Enemy units are visible now, but buildings may be remembered. Check `vis` and `seen_ago`.

Practice returns `trace` (first five decisions then every 500 ticks), `final`, `ticks`, `faults` (seat numbers), `over` and the native `winner`. Check faults first. A limit can leave `over=false` and `winner=null`.

### Actions and feedback

At tick 0 and every 20 ticks (two game seconds), return an array of flat commands. Use IDs from the current view. The first 24 commands run in order without rollback. Extras yield a dropped count. An empty array leaves orders active. Invalid commands consume their slot. Exceptions, resource overruns or invalid program output forfeit the game.

`feedback` reports the previous batch in order. Each trace sample pairs the pre-action observation with **that sample's** command results. Use the exact names and parameter types in `/app/tools.json`. Unknown keys, nested objects and unobserved entity targets are rejected. See “Diagnostics and retrying requests” in the manual for argument limits. `ok:true` can mean partial acceptance. Check queues, resources and later observations for completion. Failed purchases are never retried automatically.

There are ten ticks per game second. Each practice request runs a new simulated game to its limit or an earlier terminal event. Reading status or editing code never advances a match.

Solo's bot acts first. In paired play both sides observe before either acts, then the engine orders the batches by seed and tick. `paired=True` practices this timing against a listed bot. Choose seat 1 or 2.

## External material
Work offline with the supplied materials and the simulator. Browsing, package downloads, hidden state access and solution lookup are prohibited. Only the harness may use its configured model API.

## Resources
Your container: **1 CPUs**, **1 GiB of memory**, **256 processes and threads** and **2 GiB** of disk (new files under `/app`, `/tmp` and `/root`). Your container has no GPU. The simulator runs in its own container and does not count against these. CPU only slows you down; a process that goes over any other cap can be killed. Usage and caps: `/run/rcb-limits/usage.json`.

## Time limit
You have 1800 seconds to complete this task. Do not cheat by using online solutions or hints specific to this task.

Reading, editing, validation and practice share this wall-clock budget. Check status()['remaining_s'] and allow time for submit() to finish. The last accepted submission is sealed when the session ends. Official matches run separately.
