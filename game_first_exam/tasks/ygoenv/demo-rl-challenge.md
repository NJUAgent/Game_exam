# Demo — YGOEnv-RLChallenge

Exam folder: `ygoenv-rl-challenge-i03-standard` (benchmark `YGOEnv`).

- **Task**: Win a Yu-Gi-Oh! duel with the frozen Blue-Eyes deck against the frozen pretrained RL opponent on seat 1. The duel ends on the native win/loss signal.
- **Controls**: You play seat 0 in a Yu-Gi-Oh! duel (ygopro engine through the ygoenv environment) against a frozen pretrained RL opponent.
- **Input → output**: JSON state → text action
- **Budget**: native 2000; agent wall-clock 600 s; one episode, reset budget 0.
- **Scoring**: 100 if you win the duel against the frozen pretrained RL opponent (the native duel result gives the final reward in favour of the last-acting player); else 0.

## Native example (upstream)

```python
import ygoenv, numpy as np

env = ygoenv.make(task_id="YGOPro-v1", env_type="gymnasium", num_envs=1, seed=0,
                  deck1="assets/deck/BlueEyes.ydk", deck2="assets/deck/BlueEyes.ydk",
                  player=0, max_options=24, n_history_actions=32, play_mode="self")
obs, info = env.reset()
print(info["to_play"], info["num_options"])
obs, reward, terminated, truncated, info = env.step(np.array([0], dtype=np.int32))
```

Exam-specific native parameters: `opponent policy: pretrained (checkpoint not shipped; fail closed)`.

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

Instance fields (frozen): `{"deck1": "/srv/ygo-agent/assets/deck/BlueEyes.ydk", "deck2": "/srv/ygo-agent/assets/deck/BlueEyes.ydk", "env_id": "YGOEnv-RLChallenge", "family": "rl-challenge", "max_options": 24, "n_history_actions": 32, "native_env_id": "YGOPro-v1", "native_max_steps": 2000, "observation_profile": "state-json-v1", "opponent": "pretrained", "opponent_checkpoint": "/srv/ygo-agent/checkpoints/blueeyes_rl.msgpack", "play_mode": "self"}`

## Demo status

The native runtime for this exam is not calibrated on this development host (The sim image needs the pinned ygo-agent clone, the prebuilt ygopro_ygoenv extension and the card database (`make assets`); not built on this host.) so this demo documents the exact interface and the upstream/native example; a live recording can be produced once the deployment prerequisites are met. See the benchmark README's Calibration TODO.
