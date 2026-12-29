# Gym Sailing — Downwind Turn

The sailboat starts pointed away from the upwind buoy. Turn back upwind and reach the buoy efficiently.

## Rules

- Write a program that steers through `GameClient`. One program can make many calls. The boat moves only when an action is accepted.
- A final distance under 2.1 m scores 100. Otherwise, you earn up to 99.999999 points (100 times the fraction closed, rounded to six decimals and capped below 100) in proportion to how much of the initial gap to the 2.1 m radius you close. Only the final distance counts, and no net progress scores 0. The course ends if you reach 50 m from the buoy.
- You have one live episode without reset. The action budget is 980 steps. The native simulator also has a 3000-step limit. Each action advances 0.1 simulated seconds. No submission file is needed.

## Client

```python
from game_client import GameClient

client = GameClient()
print(client.spec()["action_schema"])  # accepted rudder strings
reply = client.observe()                # read the current state without advancing it
print(reply["observation"])

if not reply["done"]:
    reply = client.step("0", expected_step=reply["step"])  # syntax example with centered rudder
    print(reply["step"], reply["done"], reply["observation"])
```

## Observations

| Field | Meaning |
|---|---|
| `speed` | Boat speed in m/s (a nonnegative magnitude) |
| `heading` | Boat heading in radians relative to the upwind direction |
| `heading_rate` | Current angular increment in radians per simulation step |
| `bearing_to_target` | Bearing from boat to buoy in radians relative to the same upwind direction |
| `normalized_distance` | Distance to the buoy divided by 25 m |

The two angles wrap to `[-π, π)`. Zero points upwind. Positive angles turn counterclockwise. The sailboat loses forward drive very close to head-to-wind.

## Actions and feedback

Send a decimal string in `[-1, 1]` with a digit before the decimal point, such as `"-0.25"`. `"0"` centers the rudder. A positive rudder turns the heading toward smaller angles while moving forward. Steering depends on motion and reverses when moving backward.

Use the latest `step` as the next `expected_step`. Stop when `done` is true. The native goal is checked before action limits. Rejected actions spend no step. If a response is lost, call `observe()` before choosing the next action.

## External material
Use only the materials already available in your container. Do not search for or download solutions, demonstrations, or policies. External network access is limited to the model API.

## Resources
Your container: **1 CPUs**, **1 GiB of memory**, **256 processes and threads** and **2 GiB** of disk (new files under `/app`, `/tmp` and `/root`). Your container has no GPU. The simulator runs in its own container and does not count against these. CPU only slows you down; a process that goes over any other cap can be killed. Usage and caps: `/run/rcb-limits/usage.json`.

## Time limit
You have 600 seconds to complete this task. Do not cheat by using online solutions or hints specific to this task.

The wall-clock budget starts with your session and includes service startup, waiting and tool execution. At the cutoff, the episode is graded as it stands. The client's `time_left_s` reports seconds left, capped by the session monitor's conservative deadline in `/run/rcb-limits/usage.json`.
