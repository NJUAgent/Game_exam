# Demo — CREATE-ChainExpert

Exam folder: `create-chain-expert-i04-standard` (benchmark `CREATE`).

- **Task**: In the hidden CREATE Chain level, make the marker ball pass its intermediate marker goal, then make the target pass its intermediate target goal, and finally reach the final goal; use at least two valid tool placements.
- **Controls**: The frozen Chain JSON level extends the native CREATE marker mechanics with one intermediate marker goal and one intermediate target goal; exact coordinates are not disclosed, the live image shows the arena and the extra validator records the event order.
- **Input → output**: PNG image + tool list → text placement
- **Budget**: native 25; agent wall-clock 600 s; one episode, reset budget 0.
- **Scoring**: 100 if marker goal, then target goal, then final goal are reached in order, the target moved, at least 2 valid tools are placed, and no invalid/blocked placement occurs; else 0.

## Native example (upstream)

```python
import gym
import create_game
from create_game import CreateGameSettings

env = gym.make("CreateLevelPush_Det-v0")
env.set_settings(CreateGameSettings(action_random_sample=False, action_set_size=None,
                                    get_allowed_actions_fn=<curated inventory>))
obs = env.reset()                         # native render (84x84x3; high-res render available)
obs, reward, done, info = env.step([tool_index, 0.1, -0.2])  # old gym API, 4-tuple
print(obs.shape, reward, done, info["cur_goal_hit"])
```

Exam-specific native parameters: `custom frozen CreateLevelChainExam_Det-v0 JSON (marker goal -> target goal -> final goal), 25 placements, >=2 tools`.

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
  "image_png_base64": "<PNG of the live native CREATE arena, 336x336 RGB>",
  "image_height": 336,
  "image_width": 336,
  "tools": [{"index": 0, "tool_id": 2365, "type": "no_op", "label": "no_op",
             "angle": null, "length": null, "elasticity": null, "extra": {}}],
  "steps_left": 15,
  "placed_tools": 0
}
```

Instance fields (frozen): `{"env_id": "CREATE-ChainExpert", "family": "chain-expert", "min_tools": 2, "native_env_id": "CreateLevelChainExam_Det-v0", "native_max_steps": 25, "observation_profile": "image-v1", "require_chain_order": true, "require_target_hit": true, "required_marker_goals": 1, "required_target_goals": 1, "tool_profile": "curated-v1"}`

## Demo status

Recorded with the repo adapter on the pinned clvrai/create checkout (gym==0.15.3, pymunk==5.5.0, pygame==2.5.2) in a local Linux container, the repo calibration controller: **11 placements**, success=1, goal_hit=1, target_hit=1, placed_tools=2, marker_goal_hits=1, target_goal_hits=1, invalid=0, blocked=0, native_done=False (run took 0.19 s). The audit frames are the live native CREATE rendered arena.

First recorded frame: step 1, action `8 0.8 0.8`, goal_hit=0, placed_tools=1.

Last recorded frame: step 11, action `0 0.0 0.0`, goal_hit=1, placed_tools=2.


![recorded demo](demo-chain-expert.png)

The PNG above is a contact sheet of the genuine recorded run rendered by the adapter frame()/recorded trajectory as a game-style board (state-only observations; authored display, not native game pixels).
