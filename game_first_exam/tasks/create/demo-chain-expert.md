# CREATE-ChainExpert interface

In Chain, have the blue marker reach its intermediate goal, then the red target reach its own intermediate goal, then the red target reach the final green goal. Marker contact with the red target is optional.

The default native sampler supplies 40 choices for seed 3. See the [task instructions](create-chain-expert-i04-standard/instruction.md) for placement coordinates, feedback and scoring. Run the public [Oracle](create-chain-expert-i04-standard/solution/solve.sh) through Harbor as described in the [benchmark guide](README.md). It plays through the native ending.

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

![Historical illustration](demo-chain-expert.png)
