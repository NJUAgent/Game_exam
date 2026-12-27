# Orbit Wars · orbit

Finish first outright against three native starter bots. At the end, your rotating planets must produce at least 40 ships per turn in total. Exclude comets. A planet rotates when its distance from (50,50) plus its radius is strictly below 50. The match may end early if one side survives. First place uses the total number of ships on planets and in flight. A win scores 1. All other outcomes score 0.

## Rules and controls

You are seat 0. Planets are [id,owner,x,y,radius,ships,production] on a 100 by 100 map, neutral owner -1. Owned planets produce ships. Fleets travel in straight lines. Avoid the central sun, lead moving planets and outnumber defenders. Send a JSON array of [source id,angle in radians from +x,number of ships] orders. Positive y points down. [] waits.

Fleets of k ships move min(6, 1 + 5 * (ln(k)/ln(1000))**1.5) units per tick. The sun is centered at (50,50) with radius 10. The angular_velocity field gives radians per tick. The comet_planet_ids field lists the comets.

## Client

Write and run a program using the public Python client. The game waits between calls. Each accepted request advances one decision. You have 100 decisions and cannot reset. Check `steps_remaining` and `time_left_s`. Stop on `done`.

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

The wall-clock budget includes service startup, planning, waiting and tool execution. At the cutoff, the live episode is sealed and graded as it stands. The client's `time_left_s` reports seconds left, capped by the session monitor's conservative deadline in `/run/rcb-limits/usage.json`. Harbor enforces the cutoff even if you have not called the client yet. Waiting counts too: a tool call that sends input to a process that keeps running (an interactive interpreter, a simulator loop, a server) can wait for the whole wait or yield time you give it even when the answer is printed at once, so give such calls a short wait and poll again if the output is not complete, or run one-shot scripts that exit when they are done. Installing packages is not cheating (`## External material` above).
