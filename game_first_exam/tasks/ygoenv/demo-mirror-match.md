# Demo — YGOEnv-MirrorMatch

Exam folder: `ygoenv-mirror-match-i02-standard` (benchmark `YGOEnv`).

- **Task**: Win a mirror match: both seats play the frozen Blue-Eyes deck, and seat 1 is the native GreedyAI rule opponent. The duel ends on the native win/loss signal.
- **Controls**: You play seat 0 in a mirror Yu-Gi-Oh! duel (ygopro engine through the ygoenv environment); both decks are the native BlueEyes deck and the opponent seat is the native GreedyAI.
- **Input → output**: JSON state → text action
- **Budget**: native 1000; agent wall-clock 600 s; one episode, reset budget 0.
- **Scoring**: 100 if you win the duel against the native GreedyAI (the native final reward is positive for seat 0); else 0.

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

Exam-specific native parameters: `play_mode="bot" (native GreedyAI opponent), player=0, deck1/deck2="BlueEyes"`.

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

Instance fields (frozen): `{"deck1": "BlueEyes", "deck2": "BlueEyes", "env_id": "YGOEnv-MirrorMatch", "family": "mirror-match", "max_options": 24, "n_history_actions": 32, "native_env_id": "YGOPro-v1", "native_max_steps": 1000, "observation_profile": "state-json-v1", "opponent": "rule", "opponent_checkpoint": null, "play_mode": "bot"}`

## Demo status

Recorded with the repo adapter on the pinned ygoenv build in a local Linux container, a seeded random legal-option policy as p1 vs the exam's native opponent: **48 decisions**, success=1, winner=0, final_reward=0.5909090638160706, win_reason=1, native_done=True (run took 0.01 s).

First recorded step: step 1, action `3`, to_play=0, num_options=5, reward=0.0, terminated=False.

Last recorded step: step 48, action `1`, to_play=0, num_options=1, reward=0.5909090638160706, terminated=True.

The full trajectory JSON and a per-exam HTML replay live in the local `output/ygoenv-replays/` directory (untracked, like the VGC/Pyleste demos).

![recorded demo](demo-mirror-match.png)

The PNG above is a contact sheet of the genuine recorded run rendered by the adapter frame()/recorded trajectory as a game-style board (state-only observations; authored display, not native game pixels).
