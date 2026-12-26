# Arena brain API (v1)

A **brain** is one self-contained JavaScript source file that controls one team's eleven players.
It must define `function decide(view)`. The engine calls it at a target of **10 Hz** with a compact
view of the match and applies the **orders** it returns. Physics, rules, locomotion, first touch,
tackle timing, kick execution and goalkeeping are done by the engine and cannot be changed.

Optional `function init(info)` runs on each load. Only live updates can migrate state.
See your task for submission, available tools and scoring.

## Coordinates

Metres and seconds. **Your team always attacks +x**, in both halves:

- your goal is at `x = -52.5`, the opponent's goal at `x = +52.5`; the half-way line is `x = 0`;
- `z` runs across the pitch from `-34` (your left) to `+34` (your right);
- goal mouth: `|z| < 3.66`; penalty areas: within 16.5 m of a goal line and `|z| < 20.16`;
- `y` is height (only the ball has one).

Player ids are `0..10` on **both** sides: `0` goalkeeper, `1-4` defenders (1 left back, 2-3 centre
backs, 4 right back), `5-7` midfielders, `8-10` forwards (8 left, 9 centre, 10 right).
`view.me[i].id === i` and `view.opp[i].id === i`.

## The view

```js
{
  tick, time,            // sim tick (60 per second) and seconds since kick-off
  clock,                 // match minutes 0..90
  half,                  // 1 | 2
  phase,                 // 'play' | 'kickoff' | 'throwin' | 'goalkick' | 'corner' | 'freekick' | 'goal' | 'halftime' | 'fulltime'
  score: { me, opp },
  possession,            // 'me' | 'opp' | 'loose'
  ball: {
    x, z, y, vx, vz, vy,
    owner,               // id of MY player in possession, or null
    oppOwner,            // id of the OPPONENT in possession, or null
    lastTouch,           // 'me' | 'opp' | null
    inFlight,            // 'me' | 'opp' | null : whose pass is travelling
    receiver,            // id of MY intended receiver while my pass is in flight, else null
    land                 // { x, z, t } where a lofted ball comes down / my receiver meets it (t = seconds), or null
  },
  offsideLine,           // x of the second-last opponent. A team-mate beyond it (and beyond the ball, in their half) is offside.
  setPiece,              // null, or { type, mine, takerId, x, z, penalty, indirect } (takerId only when mine)
  me:  [ { id, role, x, z, vx, vz, stamina, hasBall, state, active }, ... 11 ],
  opp: [ { id, role, x, z, vx, vz, stamina, hasBall, state, active }, ... 11 ]
}
```

- `role`: `'GK' | 'DF' | 'MF' | 'FW'`. `stamina`: 0..1 (sprinting drains it; a tired player is slower).
- `state`: `'free'` (can act), `'kick'`, `'tackle'`, `'slide'`, `'fall'`, `'dive'`, `'header'`,
  `'hold'` (a goalkeeper with the ball in his hands). Orders only take effect in `'free'` (and `'hold'` for the keeper).
- `active: false` means sent off: ignore that player.
- The view and everything in it is **frozen** (read-only). Top speed is about 8 m/s sprinting, 5.5 m/s jogging.

The view contains neither opponent code nor opponent orders. Velocities are in metres per second.
Use `id !== null` to test ownership because 0 is a valid goalkeeper ID.

## Orders

Return an object keyed by your player IDs or an array of `{ id, type, ... }`. The engine checks
the first 22 entries. A malformed order is dropped individually. The last valid order for an ID wins.
A new order set replaces the old one. The built-in AI handles missing or inapplicable orders.
Validation checks the format. Execution also depends on possession, phase and player state.
A question mark below marks an optional field. Use finite numbers and integer IDs from 0 to 10.

### Outfield players without the ball

| order | meaning |
|---|---|
| `{ type: 'moveTo', x, z, sprint? }` | Run to a point clipped to the pitch. `sprint: true` requests a sprint. |
| `{ type: 'holdShape' }` | Take up the built-in 4-3-3 position for the current ball position (no pressing). |
| `{ type: 'press', targetId? }` | Close down an opponent (default: the ball carrier): approach goal-side, jockey, and tackle when the ball is exposed (the engine times the tackle). With a `targetId` who does not have the ball: get tight to him. With a loose ball and no target: go for the ball. |
| `{ type: 'mark', targetId, goalSide? }` | Stay `goalSide` metres (default 1.8, range 0.5-12) on the line between opponent `targetId` and your goal. No tackling. |
| `{ type: 'chase' }` | Go to where this player can first reach a loose ball; if an opponent has it, press him. |
| `{ type: 'auto' }` | Explicitly leave this player to the built-in AI (same as giving no order). |

### The ball carrier (`view.ball.owner`)

| order | meaning |
|---|---|
| `{ type: 'pass', toId, kind?, power? }` | Pass to another active team-mate `toId`. `kind`: `'ground'` (default, to feet), `'through'` (into space ahead of his run), `'lob'` (lofted, over defenders), `'cross'` (lofted delivery into the box). Power defaults to a distance-based value. Explicit `power` is clamped to 0.05–1. |
| `{ type: 'shoot', aimZ?, power?, style? }` | Shoot. `aimZ` is the target across the goal line, clamped to −3.4…3.4 m. The engine aims if omitted. `power` defaults to 0.75 and is clamped to 0.05–1. `style`: `'placed'` (slower, accurate), `'driven'` (low and hard), `'chip'`. |
| `{ type: 'dribble', dirX, dirZ, sprint?, skill? }` | Carry the ball in a direction (normalised, length must be at least 0.000001). `skill: true` attempts a feint/trick (costs stamina, has a cooldown). |
| `{ type: 'moveTo', x, z, sprint? }` | Carry toward a point clipped to the pitch. The player may first recover the ball. |
| `{ type: 'shield' }` | Stand over the ball and protect it from the nearest opponent. |
| `{ type: 'clear', dirX?, dirZ? }` | Clear in the given direction (default upfield toward a touchline). |

An eligible outfield player can attempt a first-time `pass`, `shoot` or `clear` when the ball is
loose, within 1.7 m and at most 1.2 m high, with no kick cooldown. Otherwise these orders require
possession or a restart. A kick takes time to connect. Check later views for the actual outcome.

### Goalkeeper (id 0)

The engine handles positioning, saves and claims. After 0.8 simulation seconds in `hold`, the keeper
can `pass` (throw or roll, long kick for `lob` or `cross`) or `clear` (punt), but cannot `shoot`.
With the ball at the keeper's feet in `free`, carrier orders apply.

### Set pieces (`view.phase` is `kickoff`, `throwin`, `goalkick`, `corner` or `freekick`)

The engine walks everybody into position and keeps the required distance. If the set piece is yours
(`view.setPiece.mine`), you may give the taker (`view.setPiece.takerId`) a `pass`, `shoot` or `clear`
order: it is used as his delivery when he is ready (a throw-in turns any pass into a throw; a penalty
takes `shoot` with `aimZ`). Without an order the built-in routine chooses. Orders for other players
are ignored until play resumes.

### Engine-owned moments (orders are ignored)

- the intended receiver of your own pass is brought onto the ball by the engine;
- players who are kicking, tackling, sliding, falling or heading finish that action first;
- during `goal`, `halftime` and `fulltime` nobody takes orders.

## State and runtime

- `init(info)` receives `api`, `pitch` (length, width, goalWidth, boxDepth, boxHalfWidth), `decisionHz`,
  `halfLengthSec`, `teamName`, `roles` and `limits`. The view and info are read-only.
- Global `state` starts as an empty object. It and your top-level variables persist between calls
  in the same load. A restart can lose both. Each match starts fresh.
- On a live update, optional `migrate(oldState)` runs after `init` if the old `state` could be copied
  as JSON (up to 65,536 JavaScript string units). Return an object to replace the new `state`.
- `random()` and `Math.random()` share a seeded generator. `log(...)` and `console.log(...)` send
  recent lines to `incidents.log`. Standard JavaScript collections and `Math` are available.
  There is no filesystem, network, `require`, `import`, `process`, `Date`, timer or dynamic code evaluation.

## Limits and missed decisions

| Check | Effect |
|---|---|
| `decide` exceeds 20 ms (100 ms for the first five calls after load) | The decision is lost. Three timeouts within 10 simulation seconds trigger worker recovery. |
| Orders cannot be serialized or JSON exceeds 8,192 JavaScript string units | The decision fails. Keep the payload within 8 KiB of ASCII JSON. |
| A decision fails or is skipped | Previous orders can still apply for up to 0.5 simulation seconds from receipt. Stale orders fall back to the built-in AI. |
| Repeated errors or sustained slow decisions | 30 errors in the last 40 evaluated calls or 150 successive successful decisions with rolling median above 4 ms can trigger rollback. |

**Live match:** recovery may restart the brain or restore a previously proven version or the starter.
**Duel practice:** rollback can reload the initial candidate. **Sealed duel:** a required rollback
ends that match with a policy failure. A worker restart cannot substitute another policy.

## Reading a digest

In practice, read `result.json` → `digest` after play. In a live match, request `arena-live digest`
during play. Each live request starts a new `sinceLastDigest` interval. No digest is sent automatically.

| Field | What to check |
|---|---|
| `match` | Game clock in minutes, half, phase and goals (`score.me`, `score.opp`). |
| `brain` | Active version, decision count, `msAvg` (rolling median in ms), `msMax` and `pendingSubmission`. |
| `wholeMatch`, `sinceLastSwap`, `sinceLastDigest` | Totals, current version and interval respectively. Compare `me` and `opp` for possession, passes, shots, `onTarget` and `xg`. Displayed xG is rounded to two decimals. Scoring uses unrounded totals. |
| `opponent`, `events` | Opponent positioning summaries and recent match events. A validated order alone does not confirm execution. |
| `incidents` | Check `errors`, `timeouts` and `invalidOrders` for counts and examples. Also check `skippedDecisions`, `rollbacks`, `rejectedSubmissions` and `log`. |
| `versions` | Recent version history. Compare with `brain.version` to check which code is active. |
