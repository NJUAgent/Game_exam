# Demo — MK64-Luigi-Target

Exam folder: `mk64-luigi-target-i03-standard` (benchmark `Mario Kart 64`).

- **Task**: Finish three laps of Luigi Raceway in the native Time Trial mode within 1.25x the frozen expert reference time (the frozen target time is 150 s in this instance) with a 180 s game-time budget.
- **Controls**: You start at the frozen Luigi Raceway Time Trial start save; the target is derived from a frozen expert reference time (valid expert trajectory required; the 120 s reference is a calibration placeholder until that trajectory is recorded).
- **Input → output**: PNG image → action enum
- **Budget**: native 10800; agent wall-clock 600 s; one episode, reset budget 0.
- **Scoring**: 100 if the native race finishes with all three laps completed and the recorded game time within 1.25x the frozen expert reference time; else 0.

## Native example (upstream)

```python
# needs a Mario Kart 64 ROM at gym_mupen64plus/ROMs/marioKart.n64 and a display (Xvfb)
from gym_mupen64plus.envs.MarioKart64.discrete_envs import MarioKartDiscreteEnv

env = MarioKartDiscreteEnv(character="mario", course="LuigiRaceway")
obs = env.reset()
obs, reward, done, info = env.step(1)      # 1 = STRAIGHT
print(obs.shape, reward, done)             # live emulator frame, reward, race end
```

Exam-specific native parameters: `MarioKartDiscreteEnv(character="mario", course="LuigiRaceway"); target = 1.25 x expert reference time`.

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

Instance fields (frozen): `{"character": "mario", "course": "LuigiRaceway", "courses": null, "env_id": "MK64-Luigi-Target", "expert_reference_time_s": 120.0, "family": "luigi-target", "native_max_steps": 10800, "observation_profile": "image-v1", "race_mode": "time_trial", "target_time_s": 150.0, "targets": null}`

## Demo status

The native runtime for this exam is not calibrated in this repository (Requires a legally obtained Mario Kart 64 ROM (MD5 e19398a0fd1cc12df64fca7fbcaa82cc), mupen64plus and an X display, plus recorded valid expert trajectories for the Hard target and the Expert hidden-course limits; no live recording exists yet.) so this demo documents the exact interface and the upstream/native example; a live recording can be produced once the deployment prerequisites are met. See the benchmark README's Calibration TODO.

A demo-only synthetic display (authored, watermarked SYNTHETIC DEMO, not the native game, not usable for calibration or scoring) is committed here as `demo-luigi-target-synthetic.png`.

![synthetic demo](demo-luigi-target-synthetic.png)
