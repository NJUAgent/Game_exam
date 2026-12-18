# Demo — MK64-ThreeCourses

Exam folder: `mk64-three-courses-i04-standard` (benchmark `Mario Kart 64`).

- **Task**: This episode runs three consecutive three-lap Time Trial races on three different courses inside the same episode, with one program; finish three laps on every course within that course's frozen time limit (the course names and limits are hidden test data in the frozen instance).
- **Controls**: You start at the native menu-navigated Time Trial race start; after each race ends the next hidden course starts in the same episode. The observation is the full emulator screen only (no course names or timers are disclosed).
- **Input → output**: PNG image → action enum
- **Budget**: native 54000; agent wall-clock 600 s; one episode, reset budget 0.
- **Scoring**: 100 if all three hidden courses finish three laps within their own frozen time limits (each course has a 300 s game-time budget); else 0.

## Native example (upstream)

```python
# needs a legally obtained Mario Kart 64 ROM at gym_mupen64plus/ROMs/marioKart.n64 + mupen64plus/Xvfb
from gym_mupen64plus.envs.MarioKart64.discrete_envs import MarioKartDiscreteEnv

env = MarioKartDiscreteEnv(character="mario", course="LuigiRaceway")
obs = env.reset()
print(obs.shape)                           # (480, 640, 3) full RGB emulator frame
obs, reward, done, info = env.step(1)      # 1 = STRAIGHT (12 discrete joystick/button actions)
print(obs.shape, reward, done)             # HUD-pixel reward, end-race pixel done
```

Exam-specific native parameters: `MarioKartDiscreteEnv(character="mario", course=<hidden course>) x three hidden courses; per-course time limits; one program`.

## What the native environment really is

The real exam runs Mario Kart 64 on the mupen64plus emulator (Xvfb + OpenGL, legally obtained ROM, not shipped). The screen capture is a full 640x480 RGB emulator frame; the policy chooses one of 12 discrete controller actions per frame (joystick X/Y plus A/B combinations from `MarioKartDiscreteEnv`); rewards come from HUD-pixel checkpoint/lap tracking and the end-race pixel; laps/times are read from the game HUD; courses/characters are chosen through native menu navigation (8 characters, 16 courses, 3-lap Time Trial); reset/restart uses menu navigation and the upstream code targets the legacy gym API. The 60 Hz/control-step cadence and frame skip are uncalibrated placeholders; the synthetic HUD also draws authored annotations (the policy-action box) that is not part of the native game HUD, and the LAP/TIME fields are an approximation of the native Time Trial HUD. The committed demo image is an authored pseudo-3D style illustration with explicit SYNTHETIC DEMO watermarks, not an emulator capture, not the native screen and not usable for calibration or scoring - the ROM is not redistributed, so no real capture can be committed here. Its scenes are stylized approximations of the course settings (park stadium circuit, farm pastures, beach/ocean, castle grounds), not authentic track geometry or game assets; the LAP/TIME HUD is approximated and the policy-action box is a labelled synthetic annotation.

## This repo client demo

```python
from game_client import GameClient

game = GameClient()
spec = game.spec()                            # interface settings
print(spec["action_schema"])                  # action format / enum
print(spec["reset_budget"])                   # 0: no resets
obs = game.observe()                          # snapshot without spending a step
print(obs["step"], obs["done"])
if not obs["done"]:
    print(obs["observation"])                 # see the observation shape below
# obs = game.step(<an action from the action schema>, expected_step=obs["step"])
```

Expected observation shape (JSON skeleton, not a recorded frame):

```json
{
  "image_png_base64": "<PNG of the full 640x480 live mupen64plus screen>",
  "image_height": 480,
  "image_width": 640
}
```

Instance fields (frozen): `{"character": "mario", "course": null, "courses": "<hidden test data>", "env_id": "MK64-ThreeCourses", "expert_reference_time_s": null, "family": "three-courses", "native_max_steps": 54000, "observation_profile": "image-v1", "race_mode": "time_trial", "target_time_s": null, "targets": "<hidden test data>"}`

## Demo status

The native runtime for this exam is not calibrated in this repository (Requires a legally obtained Mario Kart 64 ROM (MD5 e19398a0fd1cc12df64fca7fbcaa82cc), mupen64plus and an X display, plus recorded valid expert trajectories for the Hard target and the Expert hidden-course limits; no live recording exists yet.) so this demo documents the exact interface and the upstream/native example; a live recording can be produced once the deployment prerequisites are met. See the benchmark README's Calibration TODO.

A demo-only synthetic display (authored, watermarked SYNTHETIC DEMO, not the native game, not usable for calibration or scoring) is committed here as `demo-three-courses-synthetic.png`.

![synthetic demo](demo-three-courses-synthetic.png)
