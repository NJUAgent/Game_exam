# Collab-Overcooked · Coordinate the kitchen

**Task.** Work with your teammate to prepare and deliver the Chef’s order by **joint kitchen step 97** (inclusive).

## Rules
- Control your assigned role with a program. Your teammate controls the other role.
- Use the public dialogue to coordinate. Chef receives the recipe. Assistant receives its own view and public dialogue.
- You get one episode with no reset or undo. Keep your control script under `/app/output/`.

## Scoring
Earn **70 × SR + 30 × PC** points. SR is 1 for delivery by step 97 and 0 otherwise. PC is the mean of the two roles’ action sequence matches against reference plans. Missing required actions and extra actions can lower PC. Dialogue has no separate point value.

Count completed joint actions from 1 using `kitchen_steps`. Delivery ends the episode, even if late. The kitchen stops after at most 120 joint actions or when time runs out. If you miss the delivery deadline, only completed actions logged at timestamps 0 through 95 count toward PC. The native log starts at timestamp 0.

## Client
```python
from game_client import GameClient

game = GameClient()
obs = game.observe()
print(game.spec()["instructions"])  # role, available actions and plan syntax when ready
print(obs["step"], obs["kitchen_steps"], obs["time_left_s"])
print(obs["observation"])           # current role view and dialogue, or None while waiting
# Syntax example while obs["ready"] is true:
# game.step("wait(1)", expected_step=obs["step"])
```

### Observations
Poll `observe()` while waiting. Submit only when `ready` is true and stop when `done` is true. Both `observe()` and `status()` report your decision number (`step`), completed joint kitchen actions (`kitchen_steps`) and seconds left on the shared kitchen clock (`time_left_s`). Reading these values does not submit a plan.

The shared wall clock starts after both roles are set up. Time spent talking, waiting and running tools counts against this limit. Harbor may stop the session earlier.

### Actions and feedback
Pass the current decision number as `expected_step`. Submit a native plan on one line. Separate successive actions with semicolons. Use `message=` to speak to your teammate. Dialogue can take several decisions without advancing the joint step count. When you have nothing more to say, omit `message` or pass `message="[NOTHING]"` with your plan to end your part of the exchange. `step()` returns status. Call `observe()` for the next role view and feedback. A decision can lead to several kitchen actions. If a response is lost, read `observe()` before sending another plan.

## External material
The network is open. Do not consult ready-made solutions for this order.

## Resources
Each role has its own container with **1 CPU**, **1 GiB of memory** and **128 processes and threads**. No GPU is available. The shared clock and your limits appear in `/run/rcb-limits/usage.json`. This file does not measure live usage.

## Time limit
You have 2540 seconds to complete this task. Do not cheat by using online solutions or hints specific to this task.

The wall-clock budget includes scripting and tool execution. The kitchen also applies its native timestep limit.
