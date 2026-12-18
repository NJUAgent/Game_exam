# Demo — EvoGym-WalkerEasy

Exam folder: `evogym-walker-easy-i01-standard` (benchmark `Evolution Gym`).

- **Task**: Drive the fixed EvoGym Walker robot so its centre of mass reaches the frozen target x threshold (0.40 m) within the 500-step budget.
- **Controls**: The native Walker-v0 simulation uses the frozen 2x3 robot body (3 actuators); the numeric observation vector is the only native state input.
- **Input → output**: JSON state → text action
- **Budget**: native 500; agent wall-clock 600 s; one episode, reset budget 0.
- **Scoring**: 100 if the robot centre-of-mass x coordinate reaches the frozen target_x threshold (0.40 m) before the budget/native failure; else 0.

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

Exam-specific native parameters: `Walker-v0, body2x3, target COM x >= 0.40 m, 500 steps`.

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

Instance fields (frozen): `{"body_profile": "body2x3", "env_id": "EvoGym-WalkerEasy", "family": "walker-easy", "hold_steps": null, "min_height": null, "native_env_id": "Walker-v0", "native_max_steps": 500, "observation_profile": "state-json-v1", "target_height": null, "target_x": 0.4}`

## Demo status

Recorded with the repo adapter on `evogym==2.0.0` (gymnasium==1.4.0, numpy==1.26.4) in a local Linux container, the frozen reference controller: **307 steps**, success=1, max_com_x=0.40045790796146896, max_com_y=0.21860188710580483, best_hold_streak=0, max_com_y=0.21860188710580483, native_terminated=False, native_truncated=False (run took 0.56 s). The audit frames are live native EvoGym EvoViewer frames rendered under Xvfb with software GL.

First recorded frame: step 1, action `1.10000 1.48971 0.71029`, robot_com=[0.25, 0.2037].

Last recorded frame: step 307, action `1.50141 1.07545 0.72314`, robot_com=[0.4005, 0.2178], success=1.


![recorded demo](demo-walker-easy.png)

The PNG above is a contact sheet of the genuine recorded run rendered by the adapter frame()/recorded trajectory as a game-style board (state-only observations; authored display, not native game pixels).
