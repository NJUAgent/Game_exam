# CodinGame · Seabed Security

You control two underwater drones. Scan fish and bring their scans back to the surface without losing them to monsters.

**Task.** Bank more scan points than your opponent.

## Rules

- **League 4.** Your bot plays both seat orders on each scheduled seed. The match can end early and has at most 200 game rounds. Only the player's own public observations are available to the program.
{{condition}}

## Scoring

A banked fish scores 1, 2 or 3 points for type 0, 1 or 2. Completing a colour adds 3 points. Completing a type adds 4 points. Being first to bank a fish or finish a set adds the same amount again. In normal play, scans bank at `y <= 500`. At normal score settlement, the referee also banks scans still carried by drones. A win, draw, or loss is worth 1, 0.5, or 0 respectively, averaged over both seats and all scheduled seeds. The referee assigns -1 to a disqualified bot.

{{client}}

### Observations

At startup, read the creature count, then that many rows of `id color type`. Creatures with negative types are monsters and do not score. Each round starts with your score and the opponent's score on separate lines. Then read the following seven sections in order. Each section has its row count on a separate line.

| Section | Row fields |
|---|---|
| Your banked scans | Creature ID |
| Opponent's banked scans | Creature ID |
| Your drones | `id x y emergency battery` |
| Opponent's drones | `id x y emergency battery` |
| Scans carried by either player's drones | `drone_id creature_id` |
| Creatures visible to you | `creature_id x y vx vy` |
| Radar hints for your drones | `drone_id creature_id quadrant` |

The origin is the upper left. Coordinates run from 0 to 9,999, rightward and downward. In a radar hint, `TL`, `TR`, `BL`, and `BR` are positions relative to the specified drone. Radar provides a quadrant, so an unseen creature's exact coordinates are unavailable. A monster coming within 500 units during movement causes an emergency. The drone loses unbanked scans and rises 300 units per turn until repaired at y = 0.

### Actions and feedback

Use `MOVE x y light` to move up to 600 units toward a position or `WAIT light` to sink by up to 300 units. Use integer coordinates and set `light` to 0 or 1. Fish within 800 units are scanned automatically. Light costs 5 battery for a 2,000-unit radius and requires at least 5 charge. Otherwise battery recovers by 1 up to 30. Light can attract monsters. Send one line for every own drone, including a drone in emergency. `print("WAIT 0", flush=True)` illustrates one drone's output syntax. The first set of responses has 1,000 ms and each later set has 50 ms.
