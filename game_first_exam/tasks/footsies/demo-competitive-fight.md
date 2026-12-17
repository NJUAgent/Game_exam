# Demo — Footsies-CompetitiveFight

Exam folder: `footsies-competitive-fight-i03-standard` (benchmark `FootsiesGym`).

- **Task**: Win a Footsies duel against the frozen competitive opponent: seat p2 uses a stronger attack/spacing rule. The duel ends when the native round ends (KO) or the native step budget is exhausted.
- **Controls**: seat p2 is driven by the frozen competitive rule policy.
- **Input → output**: JSON state → action enum
- **Budget**: native 3600; agent wall-clock 600 s; one episode, reset budget 0.
- **Scoring**: 100 if you win the duel (your total duel reward is higher than the opponent's at the native ending); else 0.

## Native example (upstream)

```python
import footsiesgym

env = footsiesgym.make(backend="c", device="cpu", headless=True, max_t=3600,
                       frame_skip=4, action_delay=8, use_special_charge_action=False)
obs, infos = env.reset()
print(obs["p1"].shape)                       # per-agent structured features
obs, rewards, terminateds, truncateds, infos = env.step({"p1": 2, "p2": 3})
```

Exam-specific native parameters: `opponent policy: competitive (rule)`.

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

Instance fields (frozen): `{"action_delay": 8, "agent_id": "p1", "backend": "c", "env_id": "Footsies-CompetitiveFight", "family": "competitive-fight", "frame_skip": 4, "native_max_steps": 3600, "observation_profile": "state-json-v1", "opponent": "competitive"}`

## Demo status

Recorded with the repo adapter on `footsies-gym==1.2.0` (C backend) in a local Linux container, upstream `FootsiesBot` rule AI as p1 vs the exam's frozen opponent: **61 steps**, winner `p2`, p1_reward=-1.0, p2_reward=1.0, native_done=True (run took 0.01 s).

First recorded frame: step 1, action `forward`, p1_x=-2.0, p2_x=2.0, p1_health=1, p2_health=1.

Last recorded frame: step 61, action `back`, p1_x=-2.097, p2_x=0.613, p1_health=1, p2_health=1.

The full trajectory JSON and a per-exam HTML replay live in the local `output/footsies-replays/` directory (untracked, like the VGC/Pyleste demos).

![recorded demo](demo-competitive-fight.png)

The PNG above is a contact sheet of the genuine recorded run rendered by the adapter frame()/recorded trajectory as a game-style board (state-only observations; authored display, not native game pixels).
