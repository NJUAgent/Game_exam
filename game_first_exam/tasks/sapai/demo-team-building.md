# Demo — SAPAI-TeamBuilding

Exam folder: `sapai-team-building-i01-standard` (benchmark `SAPAI Gym`).

- **Task**: Build a legal five-pet team and win one battle against the frozen seeded opponent lineup. The episode ends when the native environment ends or the first win is achieved.
- **Controls**: You play Super Auto Pets (sapai-gym environment); the player starts with the default team and shop, and the opponent lineup is frozen by a seeded generator.
- **Input → output**: JSON state → text action
- **Budget**: native 100; agent wall-clock 600 s; one episode, reset budget 0.
- **Scoring**: 100 if you reach at least 1 win before the step budget is exhausted (the frozen win target); else 0.

## Native example (upstream)

```python
from sapai_gym import SuperAutoPetsEnv
from sapai_gym.opponent_gen.opponent_generators import random_opp_generator

env = SuperAutoPetsEnv(lambda n: random_opp_generator(25), valid_actions_only=False)
obs = env.reset()                       # encoded numpy state
print(env._avail_actions().keys())      # legal action indices
obs, reward, done, info = env.step(0)   # old gym API (4-tuple)
```

Exam-specific native parameters: `opponent generator: random (frozen seed)`.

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

Instance fields (frozen): `{"env_id": "SAPAI-TeamBuilding", "family": "team-building", "native_max_steps": 100, "observation_profile": "state-json-v1", "opponent": "random", "opponent_seed": 0, "target_wins": 1}`

## Demo status

The native runtime for this exam is not calibrated on this development host (Installs from pinned git commits (not on PyPI); gym==0.21.0 compatibility on Python 3.12 must be verified.) so this demo documents the exact interface and the upstream/native example; a live recording can be produced once the deployment prerequisites are met. See the benchmark README's Calibration TODO.
