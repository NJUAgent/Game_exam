# Demo — SAPAI-MultiSeed10Wins

Exam folder: `sapai-multi-seed-10wins-i04-standard` (benchmark `SAPAI Gym`).

- **Task**: Play five consecutive arena runs from fresh shops with frozen hidden seeds; in at least four of the five runs, reach ten wins before losing all lives or exhausting the run budget.
- **Controls**: This exam runs five independent SAPAI arena runs in one episode, each with its own hidden shop/opponent seed and a 1000-action budget; the seeds are not shown in the observation.
- **Input → output**: JSON state → text action
- **Budget**: native 5000; agent wall-clock 600 s; one episode, reset budget 0.
- **Scoring**: 100 if at least 4 of the 5 runs reach 10 wins before losing all lives or exhausting their budgets; else 0.

## Native example (upstream)

```python
from sapai_gym import SuperAutoPetsEnv
from sapai_gym.opponent_gen.opponent_generators import random_opp_generator

env = SuperAutoPetsEnv(lambda n: random_opp_generator(25), valid_actions_only=False)
obs = env.reset()                       # encoded numpy state
print(env._avail_actions().keys())      # legal action indices
obs, reward, done, info = env.step(0)   # old gym API (4-tuple)
```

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
  "state": {"gold": 10, "wins": 0, "lives": 5, "turn": 1, "team": [null, ...], "shop": [...], "target_wins": 1, "steps_left": 100},
  "legal_actions": [0, 1, 12]
}
```

Instance fields (frozen): `{"env_id": "SAPAI-MultiSeed10Wins", "family": "multi-seed-10wins", "max_losses": null, "native_max_steps": 5000, "observation_profile": "state-json-v1", "opponent": "biggest_numbers_horizontal", "opponent_seed": 3, "run_seeds": [2, 7, 11, 16, 20], "runs": 5, "runs_required": 4, "target_wins": 10}`

## Demo status

The native runtime for this exam is not calibrated yet (Installs from pinned git commits (not on PyPI): sapai@e4c2496d (has Shop.shop_slots) + sapai-gym@8d7e317, gym==0.26.2, scikit-learn==1.3.2 on Python 3.12; verified in a real local run (see the per-exam demos).) so this demo documents the exact interface and the upstream/native example; a live recording can be produced once the deployment prerequisites are met. See the benchmark README's Calibration TODO. A demo-only synthetic display (authored, watermarked SYNTHETIC DEMO, not the native game, not usable for calibration or scoring) is committed here as `demo-multi-seed-10wins-synthetic.png`.
