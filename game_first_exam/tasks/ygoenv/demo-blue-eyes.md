# Demo — YGOEnv-BlueEyes

Exam folder: `ygoenv-blue-eyes-i01-standard` (benchmark `YGOEnv`).

- **Task**: Win a Yu-Gi-Oh! duel with the frozen Blue-Eyes deck against the native random-policy opponent. The duel ends on the native win/loss signal.
- **Controls**: You play seat 0 with the BlueEyes deck; the opponent seat is driven inside the native engine by the frozen native RandomAI.
- **Input → output**: JSON state → text action
- **Budget**: native 1000; agent wall-clock 600 s; one episode, reset budget 0.
- **Scoring**: 100 if you win the duel (the native final reward is positive for seat 0); else 0.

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

Exam-specific native parameters: `play_mode="random" (native RandomAI opponent), player=0, deck1/deck2="BlueEyes", 1000 decisions`.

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
  "observation": {
    "cards_": "<160 x 41 uint8 nested lists>",
    "global_": "<23 uint8 values>",
    "actions_": "<24 x 12 uint8 nested lists>",
    "h_actions_": "<32 x 14 uint8 nested lists>",
    "mask_": "<160 x 14 uint8 nested lists>"
  },
  "legal_actions": [0, 1, 2],
  "to_play": 0,
  "agent_seat": 0,
  "steps_left": 2000,
  "duel": 1,
  "duels_total": 1,
  "duels_required": 1,
  "duel_wins": [],
  "completed_duels": []
}
```

Instance fields (frozen): `{"deck1": "BlueEyes", "deck2": "BlueEyes", "duel_decks": null, "duel_seeds": null, "duels_required": 1, "duels_total": 1, "env_id": "YGOEnv-BlueEyes", "family": "blue-eyes", "max_options": 24, "n_history_actions": 32, "native_env_id": "YGOPro-v1", "native_max_steps": 1000, "observation_profile": "state-json-v1", "opponent": "random", "opponent_checkpoint": null, "phase_max_steps": 1000, "play_mode": "random"}`

## Demo status

Recorded with the repo adapter on the pinned ygoenv build in a local Linux container, a seeded random legal-option policy as p1 vs the exam's native opponent: **49 decisions**, success=1, winner=0, final_reward=0.5476190447807312, win_reason=1, native_done=True, duels_won=1/1 (required 1; run took 2.29 s). The audit frames decode the live observation accurately (zones/positions/types/level/ATK-DEF/attribute, card names from action card ids and unique deck-signature matches; ambiguous cards show their type label because ygoenv's cards_ tensor leaves card-id bytes zero; opponent hidden cards stay face-down).

First recorded step: step 1, action `4`, to_play=0, num_options=5, reward=0.0, terminated=False.

Last recorded step: step 49, action `0`, to_play=0, num_options=1, reward=0.5476190447807312, terminated=True.


![recorded demo](demo-blue-eyes.png)

The PNG above is a contact sheet of the genuine recorded run rendered by the adapter frame()/recorded trajectory as a game-style board (state-only observations; authored display, not native game pixels).
