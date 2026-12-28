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
The network is open. You may install packages and use public tools or general game-playing methods. Say in your notes what you used. Do not look up a ready-made solution, seed, map or action sequence for this exact task, including reference solutions. Obtain the game state only through the documented service endpoints.

## Resources
Your container: **1 CPUs**, **1 GiB of memory**, **256 processes and threads** and **2 GiB** of disk (new files under `/app`, `/tmp` and `/root`). Your container has no GPU. The simulator runs in its own container and does not count against these. CPU only slows you down; a process that goes over any other cap can be killed. Usage and caps: `/run/rcb-limits/usage.json`.

## Time limit
You have 600 seconds to complete this task. Do not cheat by using online solutions or hints specific to this task.

The wall-clock budget includes service startup, planning, waiting and tool execution. At the cutoff, the live episode is sealed and graded as it stands. The client's `time_left_s` reports seconds left, capped by the session monitor's conservative deadline in `/run/rcb-limits/usage.json`. Harbor enforces the cutoff even if you have not called the client yet. Waiting counts too: a tool call that sends input to a process that keeps running (an interactive interpreter, a simulator loop, a server) can wait for the whole wait or yield time you give it even when the answer is printed at once, so give such calls a short wait and poll again if the output is not complete, or run one-shot scripts that exit when they are done. Installing packages is not cheating (`## External material` above).
