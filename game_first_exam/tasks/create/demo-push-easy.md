# CREATE-PushEasy interface

Move the red target into the green goal in Push. The target must move far enough to activate the native goal check. A marker collision is optional.

The default native sampler supplies 40 choices for seed 0. See the [task instructions](create-push-easy-i01-standard/instruction.md) for placement coordinates, feedback and scoring. Run the public [Oracle](create-push-easy-i01-standard/solution/solve.sh) through Harbor as described in the [benchmark guide](README.md). It plays through the native ending.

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

![Historical illustration](demo-push-easy.png)
