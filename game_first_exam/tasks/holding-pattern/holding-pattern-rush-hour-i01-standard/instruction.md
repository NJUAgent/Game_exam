# Holding Pattern — Rush Hour

Write a JavaScript `MyTower` controller for a simulated airport. Twelve arrivals feed from five entry fixes and ten departures share runway 09. ECHOS traffic crosses the POLAR departure route.

## Rules

- Submit your finished controller once. The simulator runs that exact source to completion; you cannot change it, retry or reset. You can check syntax and test your code on mock inputs before submitting. Only the final live episode is scored.
- Score (0–100) = `100 * (finished flights / total flights) * T / max(T, delay points + fuel points) * total flights / (total flights + 2 * collisions)`, with **T = 750**. No submission, invalid code, execution timeout or any callback error scores zero. Finish every flight without collisions or errors at or below T for full credit.
- The native reward is minus the full penalty: 1 point per second of added delay, 1 per 2 kg of extra fuel (rounded), 1000 per collision, and 2000 per unfinished flight. Delay/fuel are measured against each flight alone. The percentage score accounts for unfinished flights and collisions separately, without counting their fixed penalties again.
- A takeoff roll occupies the runway for 40 simulated seconds; a landing roll occupies it for 45. Simultaneous runway occupancy or two airborne aircraft less than 3 nautical miles apart counts as a collision. The game stops when all flights finish or 1200 simulated seconds after the last scheduled flight.

## Client

```python
import base64, zlib
from pathlib import Path
from game_client import GameClient

game = GameClient()
view = game.observe()  # Read-only: step 0, observation with schedule, rules and airport.
print(view["observation"]["schedule"])

# Call only after MyTower.js is ready. This is the only submission.
source = Path("/app/output/MyTower.js").read_bytes()
assert 0 < len(source) <= 32768
action = base64.b64encode(zlib.compress(source, 9)).decode("ascii")
assert len(action) <= 3900
reply = game.step(action, expected_step=view["step"])
print(reply["done"], reply["observation"]["status"], reply["observation"]["result"])
```

The schedule lists callsign `id`, `kind` (`arrival` or `departure`), scheduled second `t`, and entry/exit `fix`. `airport` gives dimensions, runway endpoints, FINAL and all fixes. Coordinates are nautical miles from the top-left; x increases rightward, y downward. After submission `result` contains native `score`, `collisions`, `unfinished`, `errors`, `delaySec`, `extraFuel`, `handled` and `time`, or `null` if the program could not run. `done` does not mean success.

## Controller API

Write a single UTF-8 file at `/app/output/MyTower.js` with `class MyTower extends Tower`. Implement any of these synchronous methods; omissions do nothing:

```javascript
class MyTower extends Tower {
  onStart(world) { /* before any flight appears */ }
  onArrival(plane, world) { /* arrival enters the map */ }
  onDepartureReady(plane, world) { /* departure is ready at the gate */ }
  onTick(world) { /* once every simulated second before movement */ }
  onConflict(a, b, world) { /* a new collision has already been counted */ }
}
```

- `world.time` is the simulated second. `world.planes`, `.arrivals`, `.departures` and `.waiting` list active aircraft, filtered by kind or uncleared gate departures. `world.find(id)` finds a flight by callsign or returns `null`. `world.runway` gives `name`, `threshold`, `end`, `isClear` and `occupiedBy` (plane or `null`). Other fields: `fixes`, `finalFix`, `separation`, `width`, `height`.
- Plane objects are live references, including `id`, `kind`, `state`, `x`, `y`, `heading` (degrees clockwise from north), `speed` (knots), `cleared`, `isAirborne`, `entry`, `exit`, `scheduledAt`, `waited`, `fuelBurned`, `distanceToRunway`, `eta`, `vector` and `target`. `eta` estimates arrival time in **seconds from now** at current speed, ignoring holding, or is `null` for a departure. Plane states include `scheduled`, `gate`, `takeoff`, `outbound`, `inbound`, `holding`, `final`, `landing`, `landed`, and `departed`. `plane.distanceTo(other)` is in nautical miles.
- `plane.clearToLand()` gives an arrival landing clearance; an uncleared arrival reaching FINAL circles there. `plane.clearForTakeoff()` clears a departing plane at the gate. The calls do **not** ensure separation or runway safety.
- `plane.hold()` commands an inbound/outbound aircraft to circle; `plane.resume()` ends commanded holding and cancels a detour. `plane.flyTo(x, y)` (or a point object) detours an inbound/outbound aircraft, which then returns to its route. `plane.setSpeed(knots)` clamps to 160–220 knots (default 220).
- The controller has 10 seconds to execute in the simulator. Use synchronous JavaScript only: no imports, network, filesystem, timers or real-time clock. `Math.random()` is seeded; console output is disabled.

## External material
Use only the materials already available in your container. Do not search for or download solutions, demonstrations, or policies. External network access is limited to the model API.

## Resources
Your container: **1 CPUs**, **1 GiB of memory**, **256 processes and threads** and **2 GiB** of disk (new files under `/app`, `/tmp` and `/root`). Your container has no GPU. The simulator runs in its own container and does not count against these. CPU only slows you down; a process that goes over any other cap can be killed. Usage and caps: `/run/rcb-limits/usage.json`.

## Time limit
You have 600 seconds to complete this task. Do not cheat by using online solutions or hints specific to this task.

The wall-clock budget starts with your session and includes service startup, waiting and tool execution. At the cutoff, the episode is graded as it stands. The client's `time_left_s` reports seconds left, capped by the session monitor's conservative deadline in `/run/rcb-limits/usage.json`.
