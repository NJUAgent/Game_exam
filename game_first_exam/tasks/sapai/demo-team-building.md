# Demo — SAPAI-TeamBuilding

Exam folder: `sapai-team-building-i01-standard` (benchmark `SAPAI Gym`).

- **Task**: Build a legal five-pet team and win one battle against the frozen seeded random opponent lineup before the 100-action budget is exhausted.
- **Controls**: The player starts with the default team and shop; the opponent lineup is frozen by a seeded random generator.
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

Exam-specific native parameters: `opponent generator: random (frozen seed), target 1 win, 100 actions`.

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
  "state": {
    "gold": 10, "wins": 0, "lives": 10, "turn": 1,
    "losses": 0, "max_losses": null,
    "team": [{"name": "pet-cricket", "attack": 3.0, "health": 1.0, "status": "none"}, null, null, null, null],
    "shop": [{"slot_type": "pet", "name": "pet-cricket", "cost": 3}],
    "target_wins": 10, "steps_left": 1000
  },
  "legal_actions": [0, 1, 2, 3, 62],
  "run": 1,
  "runs_total": 1,
  "runs_required_success": 1,
  "completed_runs": []
}
```

Instance fields (frozen): `{"env_id": "SAPAI-TeamBuilding", "family": "team-building", "max_losses": null, "native_max_steps": 100, "observation_profile": "state-json-v1", "opponent": "random", "opponent_seed": 0, "run_seeds": null, "runs": 1, "runs_required": 1, "target_wins": 1}`

## Demo status

Recorded with the repo adapter on `sapai-gym` + `sapai@e4c2496d` in a local Linux container, upstream `biggest_numbers_horizontal_scaling_agent` as p1 vs the exam's frozen opponent: **5 steps**, success=1, wins=1, lives=10, turn=2, losses=0, runs_won=1/1 (need 1), native_done=True (run took 0.53 s). The audit frames show both teams (own team and the upcoming opponent team from the simulator's generated opponent list); the agent observation still contains only its own state.

First recorded frame: step 1, action `2`, wins=0, lives=10, turn=1, gold=7, team=['pet-otter', None, None, None, None].

Last recorded frame: step 5, action `0`, wins=1, lives=10, turn=2, gold=10, team=['pet-otter', 'pet-fish', None, None, None].


![recorded demo](demo-team-building.png)

The PNG above is a contact sheet of the genuine recorded run rendered by the adapter frame()/recorded trajectory as a game-style board (state-only observations; authored display, not native game pixels).
