# Demo — MK64-ThreeCourses

Exam folder: `mk64-three-courses-i04-standard` (benchmark `Mario Kart 64`).

- **Task**: This episode runs three consecutive three-lap Time Trial races on three different courses inside the same episode, with one program; finish three laps on every course within that course's frozen time limit (the course names and limits are hidden test data in the frozen instance).
- **Controls**: You start at the frozen Time Trial start save; after each race ends the next hidden course starts in the same episode. The observation is the emulator screen only (no course names or timers are disclosed).
- **Input → output**: PNG image → action enum
- **Budget**: native 54000; agent wall-clock 600 s; one episode, reset budget 0.
- **Scoring**: 100 if all three hidden courses finish three laps within their own frozen time limits (each course has a 300 s game-time budget); else 0.

## Native example (upstream)

```python
# needs a Mario Kart 64 ROM at gym_mupen64plus/ROMs/marioKart.n64 and a display (Xvfb)
from gym_mupen64plus.envs.MarioKart64.discrete_envs import MarioKartDiscreteEnv

env = MarioKartDiscreteEnv(character="mario", course="LuigiRaceway")
obs = env.reset()
obs, reward, done, info = env.step(1)      # 1 = STRAIGHT
print(obs.shape, reward, done)             # live emulator frame, reward, race end
```

Exam-specific native parameters: `MarioKartDiscreteEnv(character="mario", course=<hidden course>) x three hidden courses; per-course time limits; one program`.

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
  "image_png_base64": "<PNG of the live mupen64plus screen>",
  "image_height": 240,
  "image_width": 640
}
```

Instance fields (frozen): `{"character": "mario", "course": null, "courses": ["MooMooFarm", "KoopaTroopaBeach", "RoyalRaceway"], "env_id": "MK64-ThreeCourses", "expert_reference_time_s": null, "family": "three-courses", "native_max_steps": 54000, "observation_profile": "image-v1", "race_mode": "time_trial", "target_time_s": null, "targets": [180.0, 200.0, 220.0]}`

## Demo status

The native runtime for this exam is not calibrated in this repository (Requires a legally obtained Mario Kart 64 ROM (MD5 e19398a0fd1cc12df64fca7fbcaa82cc), mupen64plus and an X display, plus recorded valid expert trajectories for the Hard target and the Expert hidden-course limits; no live recording exists yet.) so this demo documents the exact interface and the upstream/native example; a live recording can be produced once the deployment prerequisites are met. See the benchmark README's Calibration TODO.

A demo-only synthetic display (authored, watermarked SYNTHETIC DEMO, not the native game, not usable for calibration or scoring) is committed here as `demo-three-courses-synthetic.png`.

![synthetic demo](demo-three-courses-synthetic.png)
