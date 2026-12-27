# Demo — EvoGym-CatcherMedium

Exam folder: `evogym-catcher-medium-i02-standard` (benchmark `Evolution Gym`).

- **Task**: Catch the falling package in the native EvoGym Catcher task and keep its centre of mass at or above 0.50 m for at least 50 consecutive steps after it has descended.
- **Controls**: The native Catcher-v0 simulation uses the frozen 6x16 robot body (16 actuators) and a frozen initial package offset; the numeric observation plus package/progress fields are exposed.
- **Input → output**: JSON state → text action
- **Budget**: native 400; agent wall-clock 600 s; one episode, reset budget 0.
- **Scoring**: 100 if after the package descends below 1.5 m, it stays at or above the native min_height 0.50 m for the frozen 50-step hold streak; else 0.

## Native example (upstream)

```python
import gymnasium as gym
import evogym.envs
import numpy as np

import random
random.seed(1)
body = np.array([[1] * 16] * 5 + [[3, 4] * 8], dtype=int)
env = gym.make("Catcher-v0", body=body, render_mode=None)
random.seed(1)
obs, info = env.reset(seed=1)
obs, reward, terminated, truncated, info = env.step(np.ones(16))
print(obs.shape, reward, terminated, truncated)
```

Exam-specific native parameters: `Catcher-v0, body6x16, frozen task seed, package held >=50 steps above 0.50 m, 400 steps`.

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
  "observation": [0.0, 0.0, 0.0, 0.0, 0.0],
  "action_dim": 3,
  "steps_left": 500,
  "time": 0,
  "robot_com": [0.25, 0.2],
  "max_com_x": 0.25,
  "max_com_y": 0.2
}
```

Instance fields (frozen): `{"body_profile": "body6x16", "env_id": "EvoGym-CatcherMedium", "family": "catcher-medium", "hold_steps": 50, "min_height": 0.5, "native_env_id": "Catcher-v0", "native_max_steps": 400, "observation_profile": "state-json-v1", "target_height": null, "target_x": null}`

## Demo status

Recorded with the repo adapter on `evogym==2.0.0` (gymnasium==1.4.0, numpy==1.26.4) in a local Linux container, the frozen reference controller: **165 steps**, success=1, max_com_x=3.020737178053189, max_com_y=0.4050185672877761, best_hold_streak=50, max_com_y=0.4050185672877761, native_terminated=False, native_truncated=False (run took 0.74 s). The audit frames are live native EvoGym EvoViewer frames rendered under Xvfb with software GL.

First recorded frame: step 1, action `1.10000 1.10000 1.10000 1.10000 1.10000 1.10000 1.10000 1.10000 1.10000 1.10000 1.10000 1.10000 1.10000 1.10000 1.10000 1.10000`, robot_com=[3.0, 0.4026].

Last recorded frame: step 165, action `1.10000 1.10000 1.10000 1.10000 1.10000 1.10000 1.10000 1.10000 1.10000 1.10000 1.10000 1.10000 1.10000 1.10000 1.10000 1.10000`, robot_com=[3.0207, 0.4025], success=1.


![recorded demo](demo-catcher-medium.png)

The PNG above is a contact sheet of the genuine recorded run rendered by the adapter frame()/recorded trajectory for inspection. Agent observations contain numeric state only.
