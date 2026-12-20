# Orbit Wars · outnumbered

Win 4 matches of up to 90 turns each. Start with 5 ships against navigator (19 ships), vanguard (19 ships), sentinel (22 ships).

Each match uses a fresh map. A sole first place by total ships on planets and in flight earns one win. Ties, defeats and unplayed matches earn none. The primary score is wins divided by the number of scheduled matches. The binary success flag requires winning every match.

Read game.spec()["series"] for map seeds, opening ship counts, opponent styles and the per-match turn cap. Each side starts on one planet. Only the opening stock differs from the native setup. A match ends at the turn cap or once at most one side survives. The next match then starts automatically inside the same session and time budget. In the observation, match_number starts at 1, step is the current map's turn, and completed_matches lists the results. Clear any map-specific plans at a change of match_number. For expected_step always use the outer state["step"], which counts all decisions across matches.

All bots plan independently from the same public board before a turn. Starter is the native starter bot. Navigator favors high production. Vanguard gives priority to vulnerable rivals. Sentinel holds a local reserve. The three custom strategies use fleet size to estimate travel time, predict orbital motion, avoid the sun and account for visible incoming fleets. Each tracks its own recent orders until their estimated arrival and clears this memory between matches.

## Rules and controls

You are seat 0. Planets are [id,owner,x,y,radius,ships,production] on a 100 by 100 map, neutral owner -1. Owned planets produce ships. Fleets travel in straight lines. Avoid the central sun, lead moving planets and outnumber defenders. Send a JSON array of [source id,angle in radians from +x,number of ships] orders. Positive y points down. [] waits.

Fleets of k ships move min(6, 1 + 5 * (ln(k)/ln(1000))**1.5) units per tick. The sun is centered at (50,50) with radius 10. The angular_velocity field gives radians per tick. The comet_planet_ids field lists the comets.

## Client

Write and run a program using the public Python client. The game waits between calls. Each accepted request advances one decision. You have 360 decisions and cannot reset. Check `steps_remaining` and `time_left_s`. Stop on `done`.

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
You have 600 seconds to complete this task. Do not cheat by using online solutions or hints specific to this task.

This is wall-clock time from the start of your session; the time you wait for the simulator service counts. When it is up you are stopped without warning and the episode is graded as it stands at that moment. The service's `time_left_s` counts the same limit from your first request to the service, so it never runs out before your time does: your real time left is `time_left_s` minus the time you spent before that request. Plan by it. Your session started when you received this task. `/run/rcb-limits/usage.json`, rewritten every few seconds, gives the time left on this limit (`time_left_s`) and its end (`deadline_utc`), counted from a little before your session started, so it never gives you more time than you have: read it (or run `date`) before you decide that time is short, never guess. Waiting counts too: a tool call that sends input to a process that keeps running (an interactive interpreter, a simulator loop, a server) can wait for the whole wait or yield time you give it even when the answer is printed at once, so give such calls a short wait and poll again if the output is not complete, or run one-shot scripts that exit when they are done. Installing packages is not cheating (`## External material` above).
