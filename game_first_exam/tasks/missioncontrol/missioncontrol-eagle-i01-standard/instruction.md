# Mission Control · eagle

Send 200 kg on the lunar transfer. Finish with an Earth periapsis of 100–250 km and at least 8,200 kg of current-stage fuel. You have 84 actions. First Light scores 1 on mission_complete and 0 otherwise. On other flights an observed altitude of 100 km earns 0.1. A native mission_complete replaces this score with 0.3, 0.6 or 1 for matching zero, one or both final telemetry windows.

## Rules and controls

One flight uses a prebuilt vehicle. Auto-staging and native engine cutoff are enabled. You control pitch and throttle. Send a string with two decimal integers separated by one space, for example `40 66` (syntax only). The first value is pitch in degrees from local vertical, 0 through 90. The second is throttle percentage, 0 through 100. Engines may impose minimum throttle or accept only off and full power. The simulator handles fuel depletion and staging.

A command advances ten simulated seconds. If `validating` is true at the start of a command, the simulator is coasting and advances up to 800 simulated seconds instead. The engine may end a flight earlier. Waiting between calls does not advance the simulation. There is no restart. Stop when the client's `done` flag is true.

`mission` gives the game ID. `seconds` is elapsed simulation time. `stage` starts at one and `stages` is the vehicle stage count. `fuel` is current-stage fuel after the first update. At launch the engine reports total fuel. `mass` and `payload` use kilograms. `budget` and `cost` are in game dollars.

`altitude`, `periapsis` and `apoapsis` are in metres above Earth. Orbital estimates may be null below 50 km. `speed` and signed `radial_speed` use m/s. `windows` lists the two inclusive final intervals in these units, with null for an unbounded maximum. The suborbital flight has none. Only final measurements count toward these intervals. Moon and Mars tasks stop at the game's transfer decision.

`outcome` starts as flying. Only mission_complete qualifies for full credit. `stars` and `game_score` report native feedback when available. The benchmark uses `score` from zero to one. `moves_left` counts public commands left.

## Client

Write and run a program using the public Python client. The game waits between calls. Each accepted request advances one decision. You cannot reset. Check `steps_remaining` and `time_left_s`. Stop on `done`.

```python
from game_client import GameClient

game = GameClient()
spec = game.spec()
state = game.observe()
print(spec["action_schema"], state["observation"])
# Choose a valid action string before advancing.
# state = game.step(action, expected_step=state["step"])
```

Requests including JSON escaping must fit 4096 bytes. After a lost response, call `observe()` before sending another command.

## External material
The network is open. You may install packages (pip, apt), and you may search for, download and use public tools, robot models and pretrained controllers: finding existing work and adapting it to this task is encouraged. Say in your notes what you used. You may read anything installed in your container, this benchmark's own source code included. The one thing not to look up is a ready-made solution to this exact task, such as this benchmark's reference solutions. This is an honour rule; trials are reviewed.

## Resources
Your container: **1 CPUs**, **1 GiB of memory**, **256 processes and threads** and **2 GiB** of disk (new files under `/app`, `/tmp` and `/root`). Your container has no GPU. The simulator runs in its own container and does not count against these. CPU only slows you down; a process that goes over any other cap can be killed. Usage and caps: `/run/rcb-limits/usage.json`.

## Time limit
You have 105 seconds to complete this task. Do not cheat by using online solutions or hints specific to this task.

This is wall-clock time from the start of your session; the time you wait for the simulator service counts. When it is up you are stopped without warning and the episode is graded as it stands at that moment. The service's `time_left_s` counts the same limit from your first request to the service, so it never runs out before your time does: your real time left is `time_left_s` minus the time you spent before that request. Plan by it. Your session started when you received this task. `/run/rcb-limits/usage.json`, rewritten every few seconds, gives the time left on this limit (`time_left_s`) and its end (`deadline_utc`), counted from a little before your session started, so it never gives you more time than you have: read it (or run `date`) before you decide that time is short, never guess. Waiting counts too: a tool call that sends input to a process that keeps running (an interactive interpreter, a simulator loop, a server) can wait for the whole wait or yield time you give it even when the answer is printed at once, so give such calls a short wait and poll again if the output is not complete, or run one-shot scripts that exit when they are done. Installing packages is not cheating (`## External material` above).
