# Demo — EvoGym-PlatformJumperHard

Exam folder: `evogym-platformjumper-hard-i03-standard` (benchmark `Evolution Gym`).

- **Task**: Control the fixed EvoGym PlatformJumper robot so its centre of mass reaches the frozen target x threshold (0.60 m) while never falling below the platform safety height (COM y >= 0.40 m).
- **Controls**: The native PlatformJumper-v0 simulation uses the frozen 2x3 robot body (3 actuators); the native termination conditions include falling below COM y 0.40 m and tipping over.
- **Input → output**: JSON state → text action
- **Budget**: native 1000; agent wall-clock 600 s; one episode, reset budget 0.
- **Scoring**: 100 if the robot COM x reaches the frozen target_x threshold (0.60 m) while its minimum COM y stays at or above 0.40 m and no native failure termination occurs; else 0.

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

Exam-specific native parameters: `PlatformJumper-v0, body2x3, reach COM x >= 0.60 m without falling, 1000 steps`.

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

Instance fields (frozen): `{"body_profile": "body2x3", "env_id": "EvoGym-PlatformJumperHard", "family": "platformjumper-hard", "hold_steps": null, "min_height": null, "native_env_id": "PlatformJumper-v0", "native_max_steps": 1000, "observation_profile": "state-json-v1", "target_height": null, "target_x": 0.6}`

## Demo status

Recorded with the repo adapter on `evogym==2.0.0` (gymnasium==1.4.0, numpy==1.26.4) in a local Linux container, the frozen reference controller: **649 steps**, success=1, max_com_x=0.6001046079591755, max_com_y=0.7185110581539335, best_hold_streak=0, max_com_y=0.7185110581539335, native_terminated=False, native_truncated=False (run took 0.95 s). The audit frames are live native EvoGym EvoViewer frames rendered under Xvfb with software GL.

First recorded frame: step 1, action `1.10000 1.48971 0.71029`, robot_com=[0.25, 0.7037].

Last recorded frame: step 649, action `0.65970 1.40062 1.23968`, robot_com=[0.6001, 0.7052], success=1.


![recorded demo](demo-platformjumper-hard.png)

The PNG above is a contact sheet of the genuine recorded run rendered by the adapter frame()/recorded trajectory as a game-style board (state-only observations; authored display, not native game pixels).
