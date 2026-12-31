# CREATE-CannonMedium interface

In Cannon, use the blue marker to hit the red target and get the target into the green goal. This level requires marker contact before the target can activate the goal.

The default native sampler supplies 40 choices for seed 1. See the [task instructions](create-cannon-medium-i02-standard/instruction.md) for placement coordinates, feedback and scoring. Run the public [Oracle](create-cannon-medium-i02-standard/solution/solve.sh) through Harbor as described in the [benchmark guide](README.md). It plays through the native ending.

```python
from game_client import GameClient

game = GameClient()
obs = game.observe()
print(obs["observation"]["tools"])
game.save_image(obs, "/app/output/start.png")
if not obs["done"]:
    obs = game.step("0 0 0", expected_step=obs["step"])  # Wait one decision.
    print(obs["done"], obs["observation"]["steps_left"])
```

## Historical illustration

This contact sheet predates the 0.3.0 inventory and observation changes. It is not the current player view.

![Historical illustration](demo-cannon-medium.png)
