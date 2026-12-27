# Demo — AnimalAI-DetourHard

Exam folder: `animalai-detour-hard-i03-standard` (benchmark `Animal-AI`).

- **Task**: Route around the barrier walls in the frozen Animal-AI maze, avoid the red BadGoal, pass the barrier line, and collect the green GoodGoal.
- **Controls**: The custom YAML arena contains solid and transparent walls forming a detour, a red BadGoal in the dead-end side, and a green GoodGoal beyond the barrier; camera, rays, position, velocity and health are exposed.
- **Input → output**: PNG image → action enum
- **Budget**: native 1000; agent wall-clock 600 s; one episode, reset budget 0.
- **Scoring**: 100 if the agent passes beyond the frozen barrier line and collects the green goal before the 1000-decision budget without collecting the red danger reward; else 0.

## Native example (upstream)

```python
from animalai.environment import AnimalAIEnvironment
from animalai.wrappers.animalai_gymnasium import AnimalAIGymnasiumWrapper
import numpy as np

env = AnimalAIEnvironment(base_port=5005, arenas_configurations="arena.yaml",
                          play=False, useCamera=True, resolution=84,
                          useRayCasts=True, no_graphics=False, seed=2)
w = AnimalAIGymnasiumWrapper(env, include_camera=True, include_rays=True)
obs, info = w.reset()
print(obs["camera"].shape, obs["rays"].shape, obs["position"])
obs, reward, terminated, truncated, info = w.step(np.array([1, 0], dtype=np.int32))
```

Exam-specific native parameters: `custom YAML walls + transparent wall + BadGoal + barrier progress, 1000 decisions`.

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
  "image_png_base64": "<live 84x84 RGB camera PNG>",
  "image_height": 84,
  "image_width": 84,
  "rays": [1.0, 2.0],
  "position": [20.0, 0.5, 15.0],
  "velocity": [0.0, 0.0, 0.0],
  "health": 100.0,
  "steps_left": 1000,
  "goal_collected": false,
  "bad_collected": false,
  "max_elevation": 0.506
}
```

Instance fields (frozen): `{"bad_reward_threshold": -0.5, "camera_resolution": 84, "env_id": "AnimalAI-DetourHard", "family": "detour-hard", "goal_reward_threshold": 0.5, "min_elevation": null, "native_env_id": "AnimalAI-v4.4.0", "native_max_steps": 1000, "observation_profile": "image-v1", "require_button": false, "require_checkpoint": true, "use_rays": true}`

## Historical calibration (v0.1.0)

The old trace used reversed left and right action labels. The 0.2.0 solution preserves the underlying control codes.

Recorded with the repo adapter on `animalai==6.2.0` + Unity binary v4.4.0 in a local Linux container under Xvfb/software GL, the frozen reference controller: **444 decisions**, success=1, goal_collected=True, bad_collected=False, goal_step=444, button_reached=False, button_step=None, checkpoint_passed=True, checkpoint_step=198, max_elevation=0.5062015652656555 (run took 24.41 s). The audit frames are the live Animal-AI camera frames (84x84).

First recorded frame: step 1, action `forward_right`, position=[19.998, 0.49, 14.047].

Last recorded frame: step 444, action `forward_left`, position=[28.878, 0.49, 29.999], success=1.


![recorded demo](demo-detour-hard.png)

This historical contact sheet illustrates the calibration run. Use the live MP4 and action trace for each Harbor trial.
