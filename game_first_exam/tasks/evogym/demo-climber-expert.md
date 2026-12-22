# Evolution Gym · Climber

Climb the pipe and stay above the target while bracing against both walls for 30 consecutive steps. Your robot starts at COM (0.35, 0.35). All positions are in metres. The top and bottom rows each have five horizontal actuators. Each of the three middle rows has five vertical actuators.

For 30 consecutive steps, meet all three conditions.
- Raise your centre of mass (COM) to y ≥ 1.30.
- Keep your lowest vertex at y ≥ 0.95.
- Reach both pipe walls at x = 0.10 and 0.60. The leftmost vertex must be at x ≤ 0.105 and the rightmost at x ≥ 0.595.

![Native Climber simulation at step 143](demo-climber-expert.png)

## Native environment

```python
import evogym.envs
import gymnasium as gym
import numpy as np

body = np.array([[3] * 5] + [[4] * 5] * 3 + [[3] * 5], dtype=int)
env = gym.make("Climber-v2", body=body)
obs, info = env.reset(seed=3)
print(obs.shape, env.action_space.shape)  # (82,) (25,)
env.close()
```

## Exam client

```python
from game_client import GameClient

game = GameClient()
spec = game.spec()
print(spec["action_schema"], spec["reset_budget"])
obs = game.observe()  # Read without advancing physics.
if not obs["done"]:
    data = obs["observation"]
    print(data["robot_com"], data["robot_bottom"], data["hold_streak"])
    action = " ".join(["1.0"] * data["action_dim"])  # One neutral action.
    obs = game.step(action, expected_step=obs["step"])
    print(obs["step"], obs["done"], obs["observation"]["steps_left"])
```

The example demonstrates one action. The separate calibration run passed at step 143 of 1000 and earned 100 points. See the [full instructions](evogym-climber-expert-i04-standard/instruction.md).
