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

env = footsiesgym.make(backend="c", device="cpu", headless=True, max_t=3600,
                       frame_skip=4, action_delay=8, use_special_charge_action=False)
obs, infos = env.reset()
print(obs["p1"].shape)                       # per-agent structured features
obs, rewards, terminateds, truncateds, infos = env.step({"p1": 2, "p2": 3})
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
  "state": {"common_state": 1.0, "frame_count": 0.0, "player_position_x": 0.0, "velocity_x": 0.0,
            "vital_health": 100.0, "guard_health": [0, 0, 0, 0], "is_dead": 0.0,
            "player_position_x": 0.0, "opponent_player_position_x": 0.0, ...},
  "legal_actions": ["none", "back", "forward", "attack", "back_attack", "forward_attack"],
  "agent": "p1",
  "opponent": "attack"
}
```

Instance fields (frozen): `{"action_delay": 8, "agent_id": "p1", "backend": "c", "env_id": "Footsies-FiveStrongGames", "family": "five-strong-games", "frame_skip": 4, "hide_opponent": false, "native_max_steps": 20000, "observation_profile": "state-json-v1", "opponent": "sequence", "opponents": ["strong", "strong", "strong", "strong", "strong"], "phase_max_steps": 4000, "wins_required": 4}`

## Demo status

The native runtime for this exam is not calibrated yet (The C backend compiles from the package sources on first use (needs a C compiler).) so this demo documents the exact interface and the upstream/native example; a live recording can be produced once the deployment prerequisites are met. See the benchmark README's Calibration TODO. A demo-only synthetic display (authored, watermarked SYNTHETIC DEMO, not the native game, not usable for calibration or scoring) is committed here as `demo-five-strong-games-synthetic.png`.
