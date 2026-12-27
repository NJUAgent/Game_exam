# Evolution Gym · Catcher

[Task instructions](evogym-catcher-medium-i02-standard/instruction.md) describe the 12 actuator targets, numeric state and support checks. A program has one episode of up to 400 steps and 600 seconds to move the tray under the package and hold it for 50 consecutive steps.

## Native example (upstream)

```python
import gymnasium as gym
import evogym.envs
import numpy as np

import random
random.seed(1)
body = np.array([[1, 0, 0, 0, 0, 1]] * 3 + [[1] * 6, [4] * 6, [3] * 6], dtype=int)
env = gym.make("Catcher-v0", body=body, render_mode=None)
random.seed(1)
obs, info = env.reset(seed=1)
obs, reward, terminated, truncated, info = env.step(np.ones(12))
print(obs.shape, reward, terminated, truncated)
env.close()
```

## Client example

```python
from game_client import GameClient

game = GameClient()
obs = game.observe()
if not obs["done"]:
    print(obs["observation"]["tray"])
    obs = game.step(" ".join(["1.0"] * 12), expected_step=obs["step"])
```

Both snippets illustrate one neutral action. Repeating it scores zero.

## Recorded finish

The active run reached x = 2.813 m at the approach check and completed its hold at step 198 for 100 points. This is the final EvoViewer frame from the [isolated calibration](VALIDATION.md).

![Package supported in the robot tray at step 198](demo-catcher-medium.png)
