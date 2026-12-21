# Score an Academy goal

Score for your team in the native scenario `academy_pass_and_shoot_with_keeper`. You control one active player on the left team. The other players follow the engine's policies.

## Rules

Use a program to play one episode with no reset. The native scenario advances on accepted actions and may end when possession changes, the ball goes out of play, a goal is scored, or the native episode timer expires. A goal for your team passes. No file submission is required.

## Client

```python
from game_client import GameClient

game = GameClient()
print(game.spec()["action_schema"]["enum"])
obs = game.observe()
print(obs["observation"])
# obs = game.step("idle", expected_step=obs["step"])
```

A step returns the next observation, its step number and `done`. Stop sending actions after `done`. Your program can use `observe()` as needed without advancing the game.

## Observations

`left_team` and `right_team` give player positions. The matching direction fields give their motion. Coordinates are normalized, with x increasing toward the opponent's goal and y spanning the width of the pitch. `active` is the zero-based index of the controlled player in `left_team`. `ball` contains x, y and height, and `ball_direction` gives its motion. `ball_owned_team` is 0 for your team, 1 for the opponent and -1 when nobody controls the ball. `ball_owned_player` is the holder's index on that team. `score` is [your goals, opposing goals]. `steps_left` reports the native episode timer.

## Actions

Use the action names in the spec. Directional input persists until you change it or send `release_direction`. Sprint and dribble also have release actions. `idle` advances a step while retaining any sticky inputs. Pass and shot commands use the native game action semantics.

## External material
You may install packages you need (pip, apt), and you may read anything installed in your container, the simulator's and this benchmark's own source code included. Please solve the task yourself: do not search the web for, or download, a ready-made solution to it, such as published or reference solutions, recorded demonstrations, or policies trained for it. This is an honour rule; trials are reviewed. The network reaches your model's API and the package registries (PyPI, Debian / Ubuntu archives) only.

## Resources
Your container: **1 CPUs**, **1 GiB of memory**, **256 processes and threads** and **2 GiB** of disk (new files under `/app`, `/tmp` and `/root`). Your container has no GPU. The simulator runs in its own container and does not count against these. CPU only slows you down; a process that goes over any other cap can be killed. Usage and caps: `/run/rcb-limits/usage.json`.

## Time limit
You have 600 seconds to complete this task. Do not cheat by using online solutions or hints specific to this task.

This is wall-clock time from the start of your session; the time you wait for the simulator service counts. When it is up you are stopped without warning and the episode is graded as it stands at that moment. The service's `time_left_s` counts the same limit from your first request to the service, so it never runs out before your time does: your real time left is `time_left_s` minus the time you spent before that request. Plan by it. Your session started when you received this task. `/run/rcb-limits/usage.json`, rewritten every few seconds, gives the time left on this limit (`time_left_s`) and its end (`deadline_utc`), counted from a little before your session started, so it never gives you more time than you have: read it (or run `date`) before you decide that time is short, never guess. Waiting counts too: a tool call that sends input to a process that keeps running (an interactive interpreter, a simulator loop, a server) can wait for the whole wait or yield time you give it even when the answer is printed at once, so give such calls a short wait and poll again if the output is not complete, or run one-shot scripts that exit when they are done. Installing packages is not cheating (`## External material` above).
