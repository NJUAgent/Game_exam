# Pyleste · Pyleste-Custom-Spire

You control Maddy in a frozen custom 16x16 room: a spring launch and a column of balloons up a shaft, running at 30 frames per second on the native Pyleste PICO-8 emulator.

**Task.** Use the Python client below to read the room map and the character state, then submit one combined button action per native frame. Leave the room through the top edge before the native frame budget ends; if the character dies first the attempt fails. The character starts ready at the room's spawn point.

## Rules
- **Drive the room with a program.** Use the Python client to read observations and execute actions. Your program may run many frames in one execution.
- **No reset or undo.** You get one episode. Stop submitting actions when `done` is true.
- **One action = one native frame.** Each accepted action advances the emulator by one 1/30 s frame. The native frame budget is 300 native frames (10 s of game time at 30 frames per second). Spikes or leaving through the bottom kill the character and end the episode as a failure.
- The service records your live episode and grades it. Leave your main control script at `/app/output/gen.py` for the record.
- **Nothing is put into your context automatically.** Observations come back as JSON in a Python dictionary. What you print, inspect and store is your code's decision.

## Scoring
You earn **100 points** if the character leaves the room through the top edge on or before the last allowed frame. A death, a frame-budget timeout or any other outcome earns **0 points**.

## Client (`/app/game_client.py`)
```python
from game_client import GameClient

game = GameClient()
spec = game.spec()                            # interface settings
print(spec["action_schema"]["enum"])          # the 15 combined button action names
print(spec["reset_budget"])                   # 0: no resets

obs = game.observe()                          # current snapshot without spending a frame
print(obs["step"], obs["done"])               # accepted frames so far and whether the episode ended
if not obs["done"]:
    data = obs["observation"]                 # room map, objects and character state as JSON
    for row in data["map"]:                   # 16 rows of 16 characters, top row first
        print(row)
    print(data["player"])                     # character state (None on room exit or death)

# Replace "right" with an action chosen from the observation.
# if not obs["done"]:
#     obs = game.step("right", expected_step=obs["step"])  # one native frame
#     print(obs["step"], obs["done"], obs["observation"]["outcome"])
```

### Observations
`observation` holds `level_id`, `outcome` (`None` while running, `"exited"` after leaving the room through the top, `"dead"` after a death), `map`, `objects` and `player`.

- `map` is the decoded 16x16 room layout as 16 rows of 16 characters: `#` solid terrain, `~` ice, `^`/`v`/`<`/`>` spikes pointing up/down/left/right, `s` spring, `b` balloon, `c` crumble block, `p` spawn, `=` moving platform, `f` fake wall, `k` key, `C` chest, `*` fruit, `F` flying fruit, `.` empty, `?` other.
- `objects` lists the live entities other than the character as `{"type", "x", "y"}` in pixels from the room's top-left: `balloon`, `spring`, `fall_floor`, `platform`, `fruit`, `fly_fruit`, `fake_wall`, `player_spawn`, `key`, `chest`.
- `player` is `None` after room exit or death; otherwise `x`, `y` pixels from the room's top-left (hitbox 6x5 at offset (1, 3)), `rem_x`/`rem_y` subpixel remainders, `spd_x`/`spd_y` pixels per frame, `grace` coyote frames, `djump` remaining dashes, `dash_time` dash frames left, `p_jump` whether jump was held last frame, `dash_target_x`/`dash_target_y` the active dash target direction.

Tiles are 8 px and the room is 128x128 px; x grows right and y grows down. The room exit triggers when the character's y goes below -4.

### Actions and feedback
`step()` applies one of the 15 action names for one native frame and returns the next snapshot with the same fields as `observe()` (`observation`, `step`, `done`, `steps_remaining`, `time_left_s`). The actions are `none`, `left`, `right`, `jump`, `jump_left`, `jump_right`, `dash`, `dash_left`, `dash_right`, `dash_up`, `dash_up_left`, `dash_up_right`, `dash_down`, `dash_down_left`, `dash_down_right` (jump is Z, dash is X; a dash keeps its direction for its 4 native frames). `done` becomes true on the room exit (`outcome` `"exited"`), on death (`"dead"`) or at the frame budget; `steps_remaining` is `None` because the service adds no cap beyond the native frame budget. Pass the current `step` as `expected_step`; an unknown action or a stale step raises `ValueError` without advancing the game. If a reply is lost, call `observe()` to check progress. Waiting consumes wall time but no game frames. The exit reward is 1, otherwise 0. Rewards are recorded for grading and are not returned in snapshots.

## External material
You may install packages, read installed code, and use public tools and pretrained controllers. Note any external resources used. Do not look up or download a ready-made solution to this exact task, including reference solutions. Network access is open.

## Resources
Your container: **1 CPUs**, **1 GiB of memory**, **256 processes and threads** and **2 GiB** of disk (new files under `/app`, `/tmp` and `/root`). Your container has no GPU. The simulator runs in its own container and does not count against these. CPU only slows you down; a process that goes over any other cap can be killed. Usage and caps: `/run/rcb-limits/usage.json`.

## Time limit
You have 600 seconds to complete this task. Do not cheat by using online solutions or hints specific to this task.

Native environment initialization finishes before the session monitor starts. The budget includes planning, tool execution and waiting after initialization. At the cutoff, the live episode is sealed and graded as it stands. The client's `time_left_s` is capped by the session monitor's conservative deadline in `/run/rcb-limits/usage.json`. Harbor enforces the cutoff even if you have not called the client yet. Waiting counts too: a tool call that sends input to a process that keeps running (an interactive interpreter, a simulator loop, a server) can wait for the whole wait or yield time you give it even when the answer is printed at once, so give such calls a short wait and poll again if the output is not complete, or run one-shot scripts that exit when they are done. Installing packages is not cheating (`## External material` above).
