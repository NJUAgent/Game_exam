# MazeBench · Connected world

Explore a world of 256 connected rooms. You are `P`. Collect the 100 gems marked `G`. Walking off an open edge takes you to another room.

## Rules
- Use the Python client to play one continuous episode. Your program may issue commands in a loop. No episode restart is available.
- Each distinct gem adds one point. Credited gems stay collected after undo, reset and room changes. Only collecting all 100 wins.
- Stop on `done`. There is no action cap (`steps_remaining` is `None`). The time limit still applies. You keep collected gems if you run out of time or stop early.
- Exploration is reported separately as the fraction of distinct rooms visited out of 256. Visiting a room adds no gem points.
- The live episode determines your score. Keep your main script under `/app/output/`. Your program must display or save the observations you want to inspect.

## Client (`/app/game_client.py`)
```python
from game_client import GameClient

game = GameClient()
print(game.spec()["action_schema"])
state = game.observe()                      # current view, no move
print(state["observation"]["level"])
if not state["done"]:
    state = game.step("camera up", expected_step=state["step"])  # syntax example
    print(state["step"], state["done"], state["steps_remaining"])
```

## Observations
`observation.level` is the current ASCII view. Its height depends on the camera angle. `room`, `visited_rooms`, `camera`, `player`, `game_status`, `gems_collected` and `gems_remaining_in_room` describe the current position and progress. Player coordinates use the native room and world axes. Changing the camera changes the view and movement directions. `last` describes the last native command.

## Actions and feedback
- Send one of `up`, `down`, `left`, `right`, `camera up`, `camera down`, `camera left`, `camera right`, `undo` or `reset`. Reset restores the room entry state. After `dead`, use undo, reset or a visited room to resume.
- `room HxI` illustrates the format for a visited room. Use two uppercase letters A–P separated by lowercase x. This starts a fresh visit at the authored spawn.
- The clock advances by one command per accepted action, including blocked moves. `observation.error` reports a refused room visit or movement while dead. These use one submission but leave `action_count` and the board unchanged.
- Use the latest `step` as `expected_step`. If a response is lost, call `observe()` before continuing. A malformed command outside the action pattern is rejected without advancing.

## External material
You may use general programming tools and libraries. Obtain all game observations through the client. Do not look up maps, routes, source data or solutions for this world.

## Resources
Your container: **1 CPUs**, **2 GiB of memory**, **256 processes and threads** and **2 GiB** of disk (new files under `/app`, `/tmp` and `/root`). Your container has no GPU. The simulator runs in its own container and does not count against these. CPU only slows you down; a process that goes over any other cap can be killed. Usage and caps: `/run/rcb-limits/usage.json`.

## Time limit
You have 43200 seconds to complete this task. Do not cheat by using online solutions or hints specific to this task.

This is wall-clock time from the start of your session; the time you wait for the simulator service counts. When it is up you are stopped without warning and the episode is graded as it stands at that moment. The service's `time_left_s` counts the same limit from your first request to the service, so it never runs out before your time does: your real time left is `time_left_s` minus the time you spent before that request. Plan by it. Your session started when you received this task. `/run/rcb-limits/usage.json`, rewritten every few seconds, gives the time left on this limit (`time_left_s`) and its end (`deadline_utc`), counted from a little before your session started, so it never gives you more time than you have: read it (or run `date`) before you decide that time is short, never guess. Waiting counts too: a tool call that sends input to a process that keeps running (an interactive interpreter, a simulator loop, a server) can wait for the whole wait or yield time you give it even when the answer is printed at once, so give such calls a short wait and poll again if the output is not complete, or run one-shot scripts that exit when they are done. Installing packages is not cheating (`## External material` above).
