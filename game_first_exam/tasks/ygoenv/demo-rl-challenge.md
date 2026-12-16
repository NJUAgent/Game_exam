# Demo — YGOEnv-RLChallenge

Exam folder: `ygoenv-rl-challenge-i03-standard` (benchmark `YGOEnv`).

- **Task**: Win a Yu-Gi-Oh! duel with the frozen Blue-Eyes deck against the frozen pretrained RL opponent on seat 1. The duel ends on the native win/loss signal.
- **Controls**: You play seat 0 in a Yu-Gi-Oh! duel (ygopro engine through the ygoenv environment) against a frozen pretrained RL opponent.
- **Input → output**: JSON state → text action
- **Budget**: native 2000; agent wall-clock 600 s; one episode, reset budget 0.
- **Scoring**: 100 if you win the duel against the frozen pretrained RL opponent (the native final reward is positive for seat 0); else 0.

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

Exam-specific native parameters: `play_mode="self" (pretrained opponent checkpoint not shipped; fail closed)`.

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

Instance fields (frozen): `{"deck1": "BlueEyes", "deck2": "BlueEyes", "env_id": "YGOEnv-RLChallenge", "family": "rl-challenge", "max_options": 24, "n_history_actions": 32, "native_env_id": "YGOPro-v1", "native_max_steps": 2000, "observation_profile": "state-json-v1", "opponent": "pretrained", "opponent_checkpoint": "/srv/ygo-agent/checkpoints/blueeyes_rl.msgpack", "play_mode": "self"}`

## Demo status

The native runtime for this exam is not calibrated on this development host (Verified in a local Linux container: pinned ygo-agent checkout + prebuilt ygopro_ygoenv cp312 extension + mycard card database + ygopro scripts + decks. The RL-challenge pretrained opponent is a TODO (fail closed).) so this demo documents the exact interface and the upstream/native example; a live recording can be produced once the deployment prerequisites are met. See the benchmark README's Calibration TODO.
