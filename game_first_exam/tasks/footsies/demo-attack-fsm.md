# Demo — Footsies-AttackFSM

Exam folder: `footsies-attack-fsm-i02-standard` (benchmark `FootsiesGym`).

- **Task**: Win a Footsies duel against the frozen distance-aware attack FSM opponent: the native round must end with seat p1 reward higher than seat p2 before the 4000-step budget is exhausted.
- **Controls**: Seat p2 is a frozen finite-state opponent that watches the horizontal distance: it closes in when far and attacks in range.
- **Input → output**: JSON state → action enum
- **Budget**: native 4000; agent wall-clock 600 s; one episode, reset budget 0.
- **Scoring**: 100 if you win the duel (the native round ends with seat p1 reward higher than seat p2 before the 4000-step budget); else 0.

## Native example (upstream)

```python
import footsiesgym

env = footsiesgym.make(backend="c", device="cpu", headless=True, max_t=3600,
                       frame_skip=4, action_delay=8, use_special_charge_action=False)
obs, infos = env.reset()
print(obs["p1"].shape)                       # per-agent structured features
obs, rewards, terminateds, truncateds, infos = env.step({"p1": 2, "p2": 3})
```

Exam-specific native parameters: `opponent policy: fsm_attack (distance-aware attacking FSM), 4000 steps`.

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
  "state": {"common_state": 1.0, "frame_count": 0.0, "player_position_x": 0.0, "velocity_x": 0.0,
            "vital_health": 100.0, "guard_health": [0, 0, 0, 0], "is_dead": 0.0,
            "player_position_x": 0.0, "opponent_player_position_x": 0.0, ...},
  "legal_actions": ["none", "back", "forward", "attack", "back_attack", "forward_attack"],
  "agent": "p1",
  "opponent": "attack"
}
```

Instance fields (frozen): `{"action_delay": 8, "agent_id": "p1", "backend": "c", "env_id": "Footsies-AttackFSM", "family": "attack-fsm", "frame_skip": 4, "hide_opponent": false, "native_max_steps": 4000, "observation_profile": "state-json-v1", "opponent": "fsm_attack", "opponents": null, "phase_max_steps": 4000, "wins_required": 1}`

## Demo status

Recorded with the repo adapter on `footsies-gym==1.2.0` (C backend) in a local Linux container, None as p1 vs the exam's frozen opponent: **20 steps**, success=1, winner `p1`, p1_reward=1.0, p2_reward=-1.0, phases_won=1/1 (need 1), native_done=True (run took 0.0 s).

First recorded frame: step 1, action `forward`, p1_x=-2.0, p2_x=2.0, p1_health=1, p2_health=1.

Last recorded frame: step 20, action `attack`, p1_x=-0.642, p2_x=0.758, p1_health=1, p2_health=1.


![recorded demo](demo-attack-fsm.png)

The PNG above is a contact sheet of the genuine recorded run rendered by the adapter frame()/recorded trajectory as a game-style board (state-only observations; authored display, not native game pixels).
