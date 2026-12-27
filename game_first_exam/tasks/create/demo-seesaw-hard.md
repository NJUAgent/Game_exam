# CREATE-SeesawHard interface

Guide the falling red target to the green goal in Seesaw. The intermediate target subgoal is optional.

The default native sampler supplies 40 choices for seed 2. See the [task instructions](create-seesaw-hard-i03-standard/instruction.md) for placement coordinates, feedback and scoring. Run the public [Oracle](create-seesaw-hard-i03-standard/solution/solve.sh) through Harbor as described in the [benchmark guide](README.md). It plays through the native ending.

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

![Historical illustration](demo-seesaw-hard.png)
