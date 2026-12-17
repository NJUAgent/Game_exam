# Demo — YGOEnv-RLThreeDecks

Exam folder: `ygoenv-rl-three-decks-i04-standard` (benchmark `YGOEnv`).

- **Task**: Play three consecutive duels (one 2000-decision game each) against the frozen pretrained RL opponent; each duel gives you a different hidden deck with a different mechanism, and you must win at least one duel with every deck.
- **Controls**: This exam runs three consecutive duels against the same frozen pretrained RL opponent (upstream ygoai RNNAgent, release v0.1 0546_22750M.flax_model); the three deck names and duel seeds are hidden at runtime and are not disclosed in the observation. Your single program must handle whatever deck it is given.
- **Input → output**: JSON state → text action
- **Budget**: native 6000; agent wall-clock 600 s; one episode, reset budget 0.
- **Scoring**: 100 if you win at least one duel with each of the three decks (all three duels must be won); else 0.

## Native example (upstream)

```python
from pathlib import Path
import numpy as np, ygoenv
from ygoenv.ygopro import init_module

root = Path(".")                                  # the pinned ygo-agent checkout
init_module(str(root / "assets/locale/en/cards.cdb"), str(root / "scripts/code_list.txt"),
            {p.stem: str(p) for p in (root / "assets/deck").glob("*.ydk")})
env = ygoenv.make(task_id="YGOPro-v1", env_type="gymnasium", num_envs=1, seed=0,
                  deck1="BlueEyes", deck2="BlueEyes", player=0, max_options=24,
                  n_history_actions=32, play_mode="random")   # or "bot"
obs, info = env.reset()
print(list(obs), info["num_options"], info["to_play"])
obs, reward, terminated, truncated, info = env.step(np.array([0], dtype=np.int32))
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
  "observation": {"cards": [...], "global": [...], "actions": [...], "h_actions": [...], "mask": [...]},
  "legal_actions": [0, 1, 2],
  "to_play": 0,
  "agent_seat": 0,
  "steps_left": 1000
}
```

Instance fields (frozen): `{"deck1": "BlueEyes", "deck2": "BlueEyes", "duel_decks": ["Hero", "SkyStrikerAce", "Eld"], "duel_seeds": [7, 19, 31], "duels_required": 3, "duels_total": 3, "env_id": "YGOEnv-RLThreeDecks", "family": "rl-three-decks", "max_options": 24, "n_history_actions": 32, "native_env_id": "YGOPro-v1", "native_max_steps": 6000, "observation_profile": "state-json-v1", "opponent": "pretrained", "opponent_checkpoint": "/srv/ygo-agent/checkpoints/0546_22750M.flax_model", "phase_max_steps": 2000, "play_mode": "self"}`

## Demo status

The native runtime for this exam is not calibrated yet (Verified in a local Linux container: pinned ygo-agent checkout + prebuilt ygopro_ygoenv cp312 extension + mycard card database + ygopro scripts + decks; the RL-challenge opponent loads the upstream ygoai RNNAgent checkpoint (release v0.1 0546_22750M.flax_model, JAX/Flax CPU).) so this demo documents the exact interface and the upstream/native example; a live recording can be produced once the deployment prerequisites are met. See the benchmark README's Calibration TODO. A demo-only synthetic display (authored, watermarked SYNTHETIC DEMO, not the native game, not usable for calibration or scoring) is committed here as `demo-rl-three-decks-synthetic.png`.
