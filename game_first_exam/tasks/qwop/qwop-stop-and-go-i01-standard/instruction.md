# QWOP · Hard

Stay in the 8–10 m zone for at least 100 consecutive actions, including a stable run of 40 actions during that visit. Then reach 30 m. You have at most 3600 actions.

## Scoring
Use the distance at the end of each action, including action "0". The zone includes both endpoints. A stable run is a sequence of consecutive actions inside the zone whose maximum distance minus minimum distance is at most 0.5 m. It can start at any step. Leaving the zone ends that visit. Waiting or observing adds no steps.

- Your best distance earns up to 20 points, linearly from 1 to 8 m.
- Each visit earns 0.5 points per action in its longest stable run (up to 40 actions) plus 0.2 points per consecutive action inside the zone (up to 100 actions). Stable actions count toward both. Only the highest combined score from a single visit counts.
- When a single visit first meets both requirements, your best distance on subsequent actions earns up to 40 points, linearly from 10 to 30 m. Earlier distance cannot earn these points.

## Play
- Write a Python control loop for one episode. You cannot reset. Stop when `done` is true or once you have earned all available points. You do not need to submit a file.
- Each accepted action holds a key combination for six simulation frames. Send a string from `"0"` to `"15"`. Read `spec()["keys"]` for the mapping. Action `"0"` releases all keys.
- Your program receives `body` (12 groups of five normalized values for position, angle and velocity), `distance` in metres, game `time` in seconds, `native_return` and `is_success`. Print the values you need. Browser startup can offset the visible game clock and native reward. Use the accepted action count for hold durations. The exam uses distance and qualifying steps, not the clock or cumulative native reward.
- Only distances after actions count. A fall ends the episode. The falling action earns no new credit. Earlier credit survives a fall, stopping early or reaching the time limit.

## Client
```python
from game_client import GameClient

game = GameClient(startup_timeout=120, request_timeout=75)
print(game.spec()["keys"])
state = game.observe()  # No action consumed.
print(state["step"], state["steps_remaining"], state["done"], state["observation"])
# Replace this example with your chosen action. Each step returns the new state.
# state = game.step("0", expected_step=state["step"])
```

If a response is lost, call `observe()` to check the current step before acting again.

## External material
The network is open. You may install packages and use public tools or general game-playing methods. Say in your notes what you used. Do not look up a ready-made solution, seed, map or action sequence for this exact task, including reference solutions. Obtain the game state only through the documented service endpoints.

## Resources
Your container: **2 CPUs**, **2 GiB of memory**, **256 processes and threads** and **2 GiB** of disk (new files under `/app`, `/tmp` and `/root`). Your container has no GPU. The simulator runs in its own container and does not count against these. CPU only slows you down; a process that goes over any other cap can be killed. Usage and caps: `/run/rcb-limits/usage.json`.

## Time limit
You have 900 seconds to complete this task. Do not cheat by using online solutions or hints specific to this task.

The wall-clock budget includes service startup, planning, waiting and tool execution. At the cutoff, the live episode is sealed and graded as it stands. The client's `time_left_s` reports seconds left, capped by the session monitor's conservative deadline in `/run/rcb-limits/usage.json`. Harbor enforces the cutoff even if you have not called the client yet. Waiting counts too: a tool call that sends input to a process that keeps running (an interactive interpreter, a simulator loop, a server) can wait for the whole wait or yield time you give it even when the answer is printed at once, so give such calls a short wait and poll again if the output is not complete, or run one-shot scripts that exit when they are done. Installing packages is not cheating (`## External material` above).
