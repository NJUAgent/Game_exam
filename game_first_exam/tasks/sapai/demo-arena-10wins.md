# Demo — SAPAI-Arena10Wins

Exam folder: `sapai-arena-10wins-i03-standard` (benchmark `SAPAI Gym`).

- **Task**: Reach ten arena wins before the player runs out of lives against the frozen opponent pool. The episode ends when the native environment ends or the tenth win is achieved.
- **Controls**: You play Super Auto Pets arena mode (sapai-gym environment); the opponent pool is frozen from the seeded biggest_numbers_horizontal generator.
- **Input → output**: JSON state → text action
- **Budget**: native 1000; agent wall-clock 600 s; one episode, reset budget 0.
- **Scoring**: 100 if you reach at least 10 wins before the step budget is exhausted (the frozen win target); else 0.

## Native example (upstream)

```python
from sapai_gym import SuperAutoPetsEnv
from sapai_gym.opponent_gen.opponent_generators import random_opp_generator

env = SuperAutoPetsEnv(lambda n: random_opp_generator(25), valid_actions_only=False)
obs = env.reset()                       # encoded numpy state
print(env._avail_actions().keys())      # legal action indices
obs, reward, done, info = env.step(0)   # old gym API (4-tuple)
```

Exam-specific native parameters: `opponent generator: biggest_numbers_horizontal (frozen seed)`.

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

Instance fields (frozen): `{"env_id": "SAPAI-Arena10Wins", "family": "arena-10wins", "native_max_steps": 1000, "observation_profile": "state-json-v1", "opponent": "biggest_numbers_horizontal", "opponent_seed": 2, "target_wins": 10}`

## Demo status

Recorded with the repo adapter on `sapai-gym` + `sapai@e4c2496d` in a local Linux container, upstream `biggest_numbers_horizontal_scaling_agent` as p1 vs the exam's frozen opponent: **97 steps**, success=1, wins=10, lives=9, turn=19, native_done=True (run took 0.45 s).

First recorded frame: step 1, action `3`, wins=0, lives=10, turn=1, gold=7, team=['pet-cricket', None, None, None, None].

Last recorded frame: step 97, action `0`, wins=10, lives=9, turn=19, gold=10, team=['pet-cricket', 'pet-duck', 'pet-mosquito', 'pet-spider', 'pet-fish'].

The full trajectory JSON and a per-exam HTML replay live in the local `output/sapai-replays/` directory (untracked, like the VGC/Pyleste demos).

![recorded demo](demo-arena-10wins.png)

The PNG above is a contact sheet of the genuine recorded run rendered by the adapter frame()/recorded trajectory as a game-style board (state-only observations; authored display, not native game pixels).
