# Pyleste · Pyleste-Custom-Spire

Clear the custom spire with a spring and a column of balloons in Pyleste. Start at the spawn point after the arrival animation. Leave through the top edge so the game advances to the next room. You have one life and at most **300 frames** of input.

## Rules and scoring

- Use a program to read the game and submit inputs through the Python client. One execution can make many calls. Keep the main control script at `/app/output/gen.py`. Scoring uses the live episode.
- Each accepted action advances one native update, including during a dash freeze. At 30 updates per simulated second, the frame budget spans 10 seconds of game time. Waiting costs wall time but never advances the emulator.
- Crossing the top edge (character y below −4) and entering the next room alive earns **100 points**, even on frame 300. The exit contributes 1 to the recorded return. Other steps contribute 0. There is no speed bonus.
- Spikes or falling below the room kill the character. The exam stops immediately before any respawn. A death, an incomplete run, a frame cutoff or a wall-clock cutoff earns **0 points**. There is no reset or undo.

## Client

```python
from game_client import GameClient

game = GameClient()
spec = game.spec()
print(spec["action_schema"]["enum"], spec["max_steps"])
obs = game.observe()  # snapshot without a frame of input
print(obs["observation"]["player"])
if not obs["done"]:
    mask = 2 | 16  # example only, right and jump in the same update
    obs = game.step(str(mask), expected_step=obs["step"])
    print(obs["done"], obs["step"], obs["steps_remaining"])
```

The program receives JSON snapshots. Use your tools to inspect them. `observe()` and `step()` return `observation`, the accepted frame count `step`, unused frames `steps_remaining`, remaining wall seconds `time_left_s` and `done`. Stop on `done`. Invalid input or a stale step raises `ValueError` without advancing the game. If a reply is lost, call `observe()` before proceeding.

## Actions

Pass one decimal **string** from `"0"` through `"63"`, with no spaces or leading zeros. Add the bits for all buttons held this frame. Zero releases all buttons.

| Left | Right | Up | Down | Jump (Z) | Dash (X) |
|---:|---:|---:|---:|---:|---:|
| 1 | 2 | 4 | 8 | 16 | 32 |

Opposite directions are legal. The engine gives right priority over left for movement and dashing. Up takes priority over down for dashes. Jump and dash trigger on new presses. During a freeze the game skips character updates, so the remembered buttons need not equal the last submitted mask.

The aliases `none`, `left`, `right`, `jump`, `jump_left`, `jump_right`, `dash`, `dash_left`, `dash_right`, `dash_up`, `dash_up_left`, `dash_up_right`, `dash_down`, `dash_down_left` and `dash_down_right` remain valid.

## Observation

- `level_id` is the current room. `outcome` is `"exited"` after a successful room change, `"dead"` after death and `None` otherwise, including a cutoff. `freeze` and `delay_restart` are native countdowns in frames. `max_djump`, `has_dashed` and `has_key` describe room state.
- `map` is a static 16 by 16 tile grid of strings, top row first. Tiles are 8 pixels wide and high. Pixel coordinates increase to the right and down from the upper left. The symbols are `#` terrain, `~` ice, `^ v < >` spikes, `s` spring, `b` balloon, `c` crumble block, `p` spawn, `=` moving platform, `f` fake wall, `k` key, `C` chest, `*` fruit, `F` flying fruit, `.` empty and `?` other.
- `player` is absent as a live character on death or during a new spawn (`None`). Otherwise it gives `x`, `y`, fractional motion remainders `rem_x`, `rem_y`, velocities `spd_x`, `spd_y` in pixels per update, `facing_left` and `on_ground`. The hitbox is 6 by 5 pixels at offset (1, 3).
- `p_jump` and `p_dash` are remembered button states. `grace` and `jbuffer` count remaining jump grace and buffered jump updates. `djump` counts remaining dashes. `dash_time` and `dash_effect_time` are active while positive. `dash_target_x`, `dash_target_y`, `dash_accel_x` and `dash_accel_y` give each axis of the native dash target and acceleration.
- `objects` lists other live entities by `type`, including position, speed and motion remainder, `sprite`, `collidable` and `hitbox` (x offset, y offset, width, height). Use this list for dynamic state. Balloons and chests have `timer`. Springs have `delay`, `hide_in`, `hide_for`. Crumble blocks have `state` and `delay`. Platforms have direction `dir` and prior x `last`. Timers count native updates.

## External material
You may install packages, read installed code, and use public tools and pretrained controllers. Note any external resources used. Do not look up or download a ready-made solution to this exact task, including reference solutions. Network access is open.

## Resources
Your container: **1 CPUs**, **1 GiB of memory**, **256 processes and threads** and **2 GiB** of disk (new files under `/app`, `/tmp` and `/root`). Your container has no GPU. The simulator runs in its own container and does not count against these. CPU only slows you down; a process that goes over any other cap can be killed. Usage and caps: `/run/rcb-limits/usage.json`.

## Time limit
You have 600 seconds to complete this task. Do not cheat by using online solutions or hints specific to this task.

Native environment initialization finishes before the session monitor starts. The budget includes planning, tool execution and waiting after initialization. At the cutoff, the live episode is sealed and graded as it stands. The client's `time_left_s` is capped by the session monitor's conservative deadline in `/run/rcb-limits/usage.json`. Harbor enforces the cutoff even if you have not called the client yet. Waiting counts too: a tool call that sends input to a process that keeps running (an interactive interpreter, a simulator loop, a server) can wait for the whole wait or yield time you give it even when the answer is printed at once, so give such calls a short wait and poll again if the output is not complete, or run one-shot scripts that exit when they are done. Installing packages is not cheating (`## External material` above).
