# Elevator Saga

Transport at least 100 passengers in 68 simulated seconds or less. The building has 6 floors and 4 elevators.

## Rules

- Control all elevators by writing a program that calls the client. A program can call it repeatedly in one run. You can read the observations it prints using your tools.
- You have one live episode, no reset, and up to 600 accepted commands. The game advances only on accepted commands, by up to 0.25 simulated seconds each.
- Score = 100 × min(1, passengers delivered / target). Multiply this by a service factor: 1 at average wait ≤7 s, 0.9 at ≥12 s, linear between. Without a native win the cap is 99.999999. No file submission is required.

## Client

```python
from game_client import GameClient

client = GameClient()
print(client.spec()["challenge"])  # The passenger target and native limit.
reply = client.observe()           # Read without advancing the game.
print(reply["step"], reply["observation"])
if not reply["done"]:
    # Syntax example only. Use the returned step in the next call.
    reply = client.step("10:2;-;-;-", expected_step=reply["step"])
    print(reply["done"], reply["observation"]["outcome"])
```

## Observations

- `floors` is a list ordered by floor number, starting at 0. Each entry shows active hall calls as `up` and `down` booleans. Passenger destinations appear as cabin buttons after boarding.
- `elevators` is ordered by elevator number. Each entry has `floor` (current native floor reading), `direction` (`up`, `down`, or `stopped`), `queue` (planned stops), `pressed` (lit cabin buttons), `load_factor` (native weight-based fraction), `capacity` (maximum passengers), and the current `up` and `down` boarding indicators.
- `transported` counts completed passenger trips. `moves` is the native elevator travel counter. `simulated_seconds`, `avg_wait_s` and `max_wait_s` are in simulated seconds. The maximum includes time since spawn for passengers still in the system. `outcome` is `running`, `won`, or `lost`.

## Actions and feedback

- Write exactly 4 commands, one per elevator, separated by `;` with no spaces. `-` leaves that elevator's controls alone. Otherwise use two boarding bits (`up` then `down`), `:`, and a comma-separated queue of up to 6 floor numbers in `0`–`5`. For example, `10:2` enables up boarding, disables down boarding and sets a one-stop queue. `11:` enables both directions with an empty queue.
- Riders exit at their destination regardless of boarding indicators. Indicators affect boarding when the elevator arrives. Keep the current target at the front of the queue to preserve its normal dwell. Replacing the queue does not cancel a move already in progress. Passengers take time to board and press the cabin button. A car can re-serve its present floor.
- Stop calling `step` when `done` is true. If the reply is lost, read `observe()` to confirm the current step before sending another command.

## External material
Use only the materials already available in your container. Do not search for or download solutions, demonstrations, or policies. External network access is limited to the model API.

## Resources
Your container: **1 CPUs**, **1 GiB of memory**, **256 processes and threads** and **2 GiB** of disk (new files under `/app`, `/tmp` and `/root`). Your container has no GPU. The simulator runs in its own container and does not count against these. CPU only slows you down; a process that goes over any other cap can be killed. Usage and caps: `/run/rcb-limits/usage.json`.

## Time limit
You have 600 seconds to complete this task. Do not cheat by using online solutions or hints specific to this task.

The wall-clock budget starts with your session and includes service startup, waiting and tool execution. At the cutoff, the episode is graded as it stands. The client's `time_left_s` reports seconds left, capped by the session monitor's conservative deadline in `/run/rcb-limits/usage.json`.
