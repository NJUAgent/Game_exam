# Demo — EvoGym-ClimberExpert

Exam folder: `evogym-climber-expert-i04-standard` (benchmark `Evolution Gym`).

- **Task**: Control the fixed EvoGym Climber-v2 robot so its centre-of-mass height reaches the frozen target_height threshold (0.225 m) within the 1000-step budget without an unstable simulation.
- **Controls**: The native Climber-v2 simulation uses the frozen 2x3 robot body (3 actuators); the native simulator returns numeric observations and has no built-in success flag.
- **Input → output**: JSON state → text action
- **Budget**: native 1000; agent wall-clock 600 s; one episode, reset budget 0.
- **Scoring**: 100 if the robot maximum centre-of-mass y reaches the frozen target_height threshold (0.225 m, calibrated from the frozen reference controller climb) before the budget/native failure; else 0.

## Native example (upstream)

```python
import gymnasium as gym
import evogym.envs
import numpy as np

body = np.array([[3, 4, 3], [1, 1, 1]], dtype=int)
env = gym.make("Walker-v0", body=body, render_mode=None)
obs, info = env.reset()
obs, reward, terminated, truncated, info = env.step(np.array([1.1, 1.4, 0.8]))
print(obs.shape, reward, terminated, truncated)
```

Exam-specific native parameters: `Climber-v2, body2x3, reach COM y >= 0.225 m (80% reference climb), 1000 steps`.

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

Instance fields (frozen): `{"body_profile": "body2x3", "env_id": "EvoGym-ClimberExpert", "family": "climber-expert", "hold_steps": null, "min_height": null, "native_env_id": "Climber-v2", "native_max_steps": 1000, "observation_profile": "state-json-v1", "target_height": 0.225, "target_x": null}`

## Demo status

Recorded with the repo adapter on `evogym==2.0.0` (gymnasium==1.4.0, numpy==1.26.4) in a local Linux container, the frozen reference controller: **916 steps**, success=1, max_com_x=0.42064959720728673, max_com_y=0.22573850395508185, best_hold_streak=0, max_com_y=0.22573850395508185, native_terminated=False, native_truncated=False (run took 2.02 s). The audit frames are live native EvoGym EvoViewer frames rendered under Xvfb with software GL.

First recorded frame: step 1, action `1.55362 0.64940 1.40613`, robot_com=[0.2577, 0.2002].

Last recorded frame: step 916, action `1.26004 0.97512 0.91084`, robot_com=[0.3564, 0.2257], success=1.


![recorded demo](demo-climber-expert.png)

The PNG above is a contact sheet of the genuine recorded run rendered by the adapter frame()/recorded trajectory as a game-style board (state-only observations; authored display, not native game pixels).
