# Evolution Gym · PlatformJumper

Jump across the first gap and land on the second platform for 20 consecutive steps. Your robot starts at COM (0.25, 0.75). All positions are in metres. The top row has three horizontal actuators. Each leg has two vertical actuators.

- Get your centre of mass (COM) over the gap with x in [2.00, 2.10] and your lowest vertex above 0.81.
- On 20 consecutive later steps, keep COM x ≥ 2.35, every vertex within x ∈ [2.10, 3.10] and the lowest vertex within 0.01 of y = 0.80.
- Keep COM y ≥ 0.40 throughout the episode.

![Native PlatformJumper simulation at step 529](demo-platformjumper-hard.png)

## Native environment

```python
import evogym.envs
import gymnasium as gym
import numpy as np

body = np.array([[3, 3, 3], [4, 0, 4], [4, 0, 4]], dtype=int)
env = gym.make("PlatformJumper-v0", body=body)
obs, info = env.reset(seed=2)
print(obs.shape, env.action_space.shape)  # (46,) (7,)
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

The example demonstrates one action. The separate calibration run passed at step 719 of 1000 and earned 100 points. See the [full instructions](evogym-platformjumper-hard-i03-standard/instruction.md).
