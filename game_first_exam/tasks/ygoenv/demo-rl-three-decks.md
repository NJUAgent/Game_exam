# Demo — YGOEnv-RLThreeDecks

Exam folder: `ygoenv-rl-three-decks-i04-standard` (benchmark `YGOEnv`).

- **Task**: Play three consecutive duels (one 2000-decision game each) against the frozen pretrained RL opponent; each duel gives you a different hidden deck with a different mechanism, and you must win at least one duel with every deck.
- **Controls**: This exam runs three consecutive duels against the same frozen pretrained RL opponent (upstream ygoai RNNAgent, release v0.1 0546_22750M.flax_model); the three deck names and duel seeds are hidden at runtime and are not disclosed in the observation. Your single program must handle whatever deck it is given.
- **Input → output**: JSON state → text action
- **Budget**: native 6000; agent wall-clock 1800 s; one episode, reset budget 0.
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

Exam-specific native parameters: `play_mode="self", seat 1 = upstream pretrained ygoai agent, 3 duels with hidden decks (names not disclosed), all three won`.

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

Instance fields (frozen): `{"deck1": "BlueEyes", "deck2": "BlueEyes", "duel_decks": "<hidden test data>", "duel_seeds": "<hidden test data>", "duels_required": 3, "duels_total": 3, "env_id": "YGOEnv-RLThreeDecks", "family": "rl-three-decks", "max_options": 24, "n_history_actions": 32, "native_env_id": "YGOPro-v1", "native_max_steps": 6000, "observation_profile": "state-json-v1", "opponent": "pretrained", "opponent_checkpoint": "/srv/ygo-agent/checkpoints/0546_22750M.flax_model", "phase_max_steps": 2000, "play_mode": "self"}`

## Demo status

Recorded with the repo adapter on the pinned ygoenv build in a local Linux container, a seeded random legal-option policy as p1 vs the exam's native opponent: **102 decisions**, success=0, winner=1, final_reward=0.5588235259056091, win_reason=1, native_done=True, duels_won=1/3 (required 3; run took 8.1 s). The audit frames decode the live observation accurately (zones/positions/types/level/ATK-DEF/attribute, card names from action card ids and unique deck-signature matches; ambiguous cards show their type label because ygoenv's cards_ tensor leaves card-id bytes zero; opponent hidden cards stay face-down).

First recorded step: step 1, action `4`, to_play=0, num_options=5, reward=0.0, terminated=False.

Last recorded step: step 102, action `0`, to_play=0, num_options=1, reward=0.0, terminated=True.


![recorded demo](demo-rl-three-decks.png)

The PNG above is a contact sheet of the genuine recorded run rendered by the adapter frame()/recorded trajectory as a game-style board (state-only observations; authored display, not native game pixels).
