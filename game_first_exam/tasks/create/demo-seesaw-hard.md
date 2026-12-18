# Demo — CREATE-SeesawHard

Exam folder: `create-seesaw-hard-i03-standard` (benchmark `CREATE`).

- **Task**: Guide the target ball to the green goal in the native CREATE Seesaw level, using at least two valid tool placements and avoiding illegal placements.
- **Controls**: The deterministic Seesaw level has a falling target, a heavy ball, a seesaw, walls and a goal; the rendered image shows the state after every placement.
- **Input → output**: PNG image + tool list → text placement
- **Budget**: native 30; agent wall-clock 600 s; one episode, reset budget 0.
- **Scoring**: 100 if the target reaches the goal at least 2 valid tools are placed, the target moved, and no invalid/blocked placement occurs; else 0.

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

Exam-specific native parameters: `CreateLevelSeesaw_Det-v0, curated 19-tool inventory, calibrated 30 placements, >=2 tools`.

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

Instance fields (frozen): `{"env_id": "CREATE-SeesawHard", "family": "seesaw-hard", "min_tools": 2, "native_env_id": "CreateLevelSeesaw_Det-v0", "native_max_steps": 30, "observation_profile": "image-v1", "require_chain_order": false, "require_target_hit": true, "required_marker_goals": 0, "required_target_goals": 0, "tool_profile": "curated-v1"}`

## Demo status

Recorded with the repo adapter on the pinned clvrai/create checkout (gym==0.15.3, pymunk==5.5.0, pygame==2.5.2) in a local Linux container, the repo calibration controller: **30 placements**, success=1, goal_hit=1, target_hit=1, placed_tools=2, marker_goal_hits=0, target_goal_hits=0, invalid=0, blocked=0, native_done=True (run took 0.39 s). The audit frames are the live native CREATE rendered arena.

First recorded frame: step 1, action `12 0.0 0.0`, goal_hit=0, placed_tools=1.

Last recorded frame: step 30, action `0 0.0 0.0`, goal_hit=1, placed_tools=2.


![recorded demo](demo-seesaw-hard.png)

The PNG above is a contact sheet of the genuine recorded run rendered by the adapter frame()/recorded trajectory as a game-style board (state-only observations; authored display, not native game pixels).
