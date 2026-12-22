# Demo — Footsies-FiveStrongGames

Exam folder: `footsies-five-strong-games-i04-standard` (benchmark `FootsiesGym`).

- **Task**: Win at least four of five consecutive duels: each 4000-step game must end with seat p1 reward higher than seat p2 before its budget is exhausted.
- **Controls**: This exam runs five consecutive duels, one 4000-step game each, against the same frozen strong opponent policy (the upstream Footsies BattleAI rule policy).
- **Input → output**: JSON state → action enum
- **Budget**: native 20000; agent wall-clock 600 s; one episode, reset budget 0.
- **Scoring**: 100 if you win at least four of the five duels (each game ends with seat p1 reward higher than seat p2 before its 4000-step budget); else 0.

## Native example (upstream)

```python
import footsiesgym

env = footsiesgym.make(backend="c", device="cpu", headless=True, max_t=4000,
                       frame_skip=4, action_delay=8, use_special_charge_action=False,
                       return_fight_state_in_infos=True)
obs, infos = env.reset()
print(obs["p1"].shape, sorted(infos["p1"].keys()))   # native per-agent fight state
obs, rewards, terminateds, truncateds, infos = env.step({"p1": 2, "p2": 3})
```

Exam-specific native parameters: `five consecutive duels vs the frozen strong FootsiesBot rule policy; >=4 wins, 4000 steps each`.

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
    "p1_position_x": 0.0, "p2_position_x": 0.0,
    "p1_velocity_x": 0.0, "p2_velocity_x": 0.0,
    "p1_vital_health": 1.0, "p2_vital_health": 1.0,
    "p1_guard_health": 3, "p2_guard_health": 3,
    "p1_current_action_id": 0, "p2_current_action_id": 0,
    "t": 0, "...": "native fight-state fields + round/frame/done/reward lists"
  },
  "legal_actions": ["none", "back", "forward", "attack", "back_attack", "forward_attack"],
  "agent": "p1",
  "opponent": "hidden",
  "phase": 1,
  "phases_total": 1,
  "phase_wins": [],
  "wins_required": 1
}
```

Instance fields (frozen): `{"action_delay": 8, "agent_id": "p1", "backend": "c", "env_id": "Footsies-FiveStrongGames", "family": "five-strong-games", "frame_skip": 4, "hide_opponent": false, "native_max_steps": 20000, "observation_profile": "state-json-v1", "opponent": "sequence", "opponents": ["strong", "strong", "strong", "strong", "strong"], "phase_max_steps": 4000, "wins_required": 4}`

## Demo status

Recorded with the repo adapter on `footsies-gym==1.2.0` (C backend) in a local Linux container, None as p1 vs the exam's frozen opponent: **1382 steps**, success=0, winner `p2`, p1_reward=1.0, p2_reward=-1.0, phases_won=3/5 (need 4), native_done=True (run took 0.16 s).

First recorded frame: step 1, action `forward`, p1_x=-2.0, p2_x=2.0, p1_health=1, p2_health=1.

Last recorded frame: step 1382, action `back_attack`, p1_x=-0.667, p2_x=1.093, p1_health=1, p2_health=1.


![recorded demo](demo-five-strong-games.png)

The PNG above is a contact sheet of the genuine recorded run rendered by the adapter frame()/recorded trajectory as a game-style board (state-only observations; authored display, not native game pixels).
