# Demo — AnimalAI-GoalEasy

Exam folder: `animalai-goal-easy-i01-standard` (benchmark `Animal-AI`).

- **Task**: Navigate the Animal-AI agent to the green GoodGoal in the frozen arena without collecting any bad reward.
- **Controls**: The frozen custom YAML arena contains the agent and a GoodGoal; the camera image, native raycasts, position, velocity and health are exposed.
- **Input → output**: PNG image → action enum
- **Budget**: native 500; agent wall-clock 600 s; one episode, reset budget 0.
- **Scoring**: 100 if the agent collects the green GoodGoal before the 500-decision budget without triggering a bad reward; else 0.

## Native example (upstream)

```python
from animalai.environment import AnimalAIEnvironment
from animalai.wrappers.animalai_gymnasium import AnimalAIGymnasiumWrapper
import numpy as np

env = AnimalAIEnvironment(base_port=5005, arenas_configurations="arena.yaml",
                          play=False, useCamera=True, resolution=84,
                          useRayCasts=True, no_graphics=False, seed=0)
w = AnimalAIGymnasiumWrapper(env, include_camera=True, include_rays=True)
obs, info = w.reset()
print(obs["camera"].shape, obs["rays"].shape, obs["position"])
obs, reward, terminated, truncated, info = w.step(np.array([1, 0], dtype=np.int32))
```

Exam-specific native parameters: `custom YAML simple GoodGoal arena, 500 decisions`.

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
  "steps_left": 500,
  "goal_collected": false,
  "bad_collected": false,
  "max_elevation": 0.506
}
```

Instance fields (frozen): `{"bad_reward_threshold": -0.5, "camera_resolution": 84, "env_id": "AnimalAI-GoalEasy", "family": "goal-easy", "goal_reward_threshold": 0.5, "min_elevation": null, "native_env_id": "AnimalAI-v4.4.0", "native_max_steps": 500, "observation_profile": "image-v1", "require_button": false, "require_checkpoint": false, "use_rays": true}`

## Historical calibration (v0.1.0)

The old trace used reversed left and right action labels. The 0.2.0 solution preserves the underlying control codes.

Recorded with the repo adapter on `animalai==6.2.0` + Unity binary v4.4.0 in a local Linux container under Xvfb/software GL, the frozen reference controller: **17 decisions**, success=1, goal_collected=True, bad_collected=False, goal_step=17, button_reached=False, button_step=None, checkpoint_passed=False, checkpoint_step=None, max_elevation=0.5062015652656555 (run took 1.01 s). The audit frames are the live Animal-AI camera frames (84x84).

First recorded frame: step 1, action `forward`, position=[20.0, 0.49, 15.047].

Last recorded frame: step 17, action `forward`, position=[20.0, 0.49, 27.756], success=1.


![recorded demo](demo-goal-easy.png)

This historical contact sheet illustrates the calibration run. Use the live MP4 and action trace for each Harbor trial.
