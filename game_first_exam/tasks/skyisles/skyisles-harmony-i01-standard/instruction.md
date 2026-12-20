# Sky Isles · harmony

Visit 6 distinct outer islands, play the five chimes in mural order and enter the portal to the bonus island.

## Rules and controls

You start on home. Move among 3D islands, crossing narrow moving planks or jumping and gliding. Every action takes 0.1 game second (six physics ticks). Time between calls does not move the character.

- Send a compass heading from `N NNE NE ENE E ESE SE SSE S SSW SW WSW W WNW NW NNW` or `wait`. East increases x and south increases z. Speed approaches 6.2 units/s with inertia. There is no steering input during `wait`.
- Append `+jump` to press jump at the start of the action. The first jump gives vertical speed 8.6. One midair jump sets it to 7.6. Gravity is 22. Append `+hold` to keep the glider active while falling without initiating a jump, e.g. `NE+hold`. Both suffixes hold the button for the six ticks. Gliding caps descent at 2.5 and raises target horizontal speed to 10.4. A jump pad launches you automatically on contact with its cap and leaves one air jump.
- Send `ring` to play the nearest chime strictly within 3 units of your position in 3D, then coast without steering for six ticks. Out of range this only consumes the decision. A wrong note resets the sequence. Falling below y = -40 respawns you near the last ground contact. Neither restores budget.
- After the last correct note the portal opens. Ringing any chime again gives replay and leaves the portal open. Its center is above the ground. Travel occurs automatically at 3D distance below 1.7.

## Observations and feedback

`position`, `velocity` and `portal` use [x,y,z] with y up. The map gives `islands` with center, surface height and radius r, `bridges` by endpoints, `pads` with cap centers and launch strengths, and `chimes` with contact centers. The `mural` lists the order. `progress` counts consecutive correct notes, `open` marks an active portal and `bonus` marks passage. `near` names a playable chime or is null. `ring` reports correct, wrong, replay or null for this action.

`grounded` includes planks, while `island` names a supporting island or is null. Check `jumps_used`, `gliding` and the respawn count `falls` to track movement.

## Scoring

Each run covers the whole game. Earn up to 20% for distinct outer islands visited, scaled linearly up to the target. An island counts when standing on it at a decision boundary. Home, bonus and bridges do not count. Earn 10% for each note in the longest correct prefix of the mural, up to 50%. Playing the wrong note resets the current sequence but preserves the best prefix. Respawns are allowed. Crossing the open portal ends the run and awards 30%. A cutoff keeps earned points.

The observation lists visited islands in visited, the island target in target, the best prefix length in best_progress and your current score in performance. Each action pays the change in score. Full credit requires all three components. Check done after each decision.

## Client

Write and run a program using the public Python client. The game waits between calls. Each accepted request advances one decision. You have 550 decisions and cannot reset. Check `steps_remaining` and `time_left_s`. Stop on `done`.

```python
from game_client import GameClient

game = GameClient()
spec = game.spec()
state = game.observe()
print(spec["action_schema"], state["observation"])
# Syntax example only. Use the latest step number for each action.
if not state["done"]:
    state = game.step("wait", expected_step=state["step"])
    print(state["step"], state["done"], state["observation"])
```

Requests including JSON escaping must fit 4096 bytes. After a lost response, call `observe()` before sending another command.

## External material
The network is open. You may install packages (pip, apt), and you may search for, download and use public tools, robot models and pretrained controllers: finding existing work and adapting it to this task is encouraged. Say in your notes what you used. You may read anything installed in your container, this benchmark's own source code included. The one thing not to look up is a ready-made solution to this exact task, such as this benchmark's reference solutions. This is an honour rule; trials are reviewed.

## Resources
Your container: **1 CPUs**, **1 GiB of memory**, **256 processes and threads** and **2 GiB** of disk (new files under `/app`, `/tmp` and `/root`). Your container has no GPU. The simulator runs in its own container and does not count against these. CPU only slows you down; a process that goes over any other cap can be killed. Usage and caps: `/run/rcb-limits/usage.json`.

## Time limit
You have 160 seconds to complete this task. Do not cheat by using online solutions or hints specific to this task.

This is wall-clock time from the start of your session; the time you wait for the simulator service counts. When it is up you are stopped without warning and the episode is graded as it stands at that moment. The service's `time_left_s` counts the same limit from your first request to the service, so it never runs out before your time does: your real time left is `time_left_s` minus the time you spent before that request. Plan by it. Your session started when you received this task. `/run/rcb-limits/usage.json`, rewritten every few seconds, gives the time left on this limit (`time_left_s`) and its end (`deadline_utc`), counted from a little before your session started, so it never gives you more time than you have: read it (or run `date`) before you decide that time is short, never guess. Waiting counts too: a tool call that sends input to a process that keeps running (an interactive interpreter, a simulator loop, a server) can wait for the whole wait or yield time you give it even when the answer is printed at once, so give such calls a short wait and poll again if the output is not complete, or run one-shot scripts that exit when they are done. Installing packages is not cheating (`## External material` above).
