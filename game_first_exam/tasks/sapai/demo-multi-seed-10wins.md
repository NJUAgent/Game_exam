# Demo — SAPAI-MultiSeed10Wins

Exam folder: `sapai-multi-seed-10wins-i04-standard` (benchmark `SAPAI Gym`).

- **Task**: Play five consecutive arena runs from fresh shops with frozen hidden seeds; in at least four of the five runs, reach ten wins before losing all lives or exhausting the run budget.
- **Controls**: This exam runs five independent SAPAI arena runs in one episode, each with its own hidden shop/opponent seed and a 1000-action budget; the seeds are not shown in the observation.
- **Input → output**: JSON state → text action
- **Budget**: native 5000; agent wall-clock 3000 s; one episode, reset budget 0.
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

Exam-specific native parameters: `five consecutive runs with hidden frozen seeds, each 1000 actions and target 10 wins; at least 4 successful runs`.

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

Instance fields (frozen): `{"env_id": "SAPAI-MultiSeed10Wins", "family": "multi-seed-10wins", "max_losses": null, "native_max_steps": 5000, "observation_profile": "state-json-v1", "opponent": "biggest_numbers_horizontal", "opponent_seed": 3, "run_seeds": "<hidden test data>", "runs": 5, "runs_required": 4, "target_wins": 10}`

## Demo status

Recorded with the repo adapter on `sapai-gym` + `sapai@e4c2496d` in a local Linux container, upstream `biggest_numbers_horizontal_scaling_agent` as p1 vs the exam's frozen opponent: **414 steps**, success=1, wins=10, lives=3, turn=16, losses=3, runs_won=5/5 (need 4), native_done=True (run took 72.81 s). The audit frames show both teams (own team and the upcoming opponent team from the simulator's generated opponent list); the agent observation still contains only its own state.

First recorded frame: step 1, action `3`, wins=0, lives=10, turn=1, gold=7, team=['pet-cricket', None, None, None, None].

Last recorded frame: step 414, action `0`, wins=10, lives=3, turn=16, gold=10, team=['pet-cricket', 'pet-otter', 'pet-beaver', 'pet-horse', 'pet-pig'].


![recorded demo](demo-multi-seed-10wins.png)

The PNG above is a contact sheet of the genuine recorded run rendered by the adapter frame()/recorded trajectory as a game-style board (state-only observations; authored display, not native game pixels).
