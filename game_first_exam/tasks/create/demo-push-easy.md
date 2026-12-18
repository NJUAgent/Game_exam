# Demo — CREATE-PushEasy

Exam folder: `create-push-easy-i01-standard` (benchmark `CREATE`).

- **Task**: Guide the red target ball to the green goal in the native CREATE Push level using the available tools.
- **Controls**: The level starts in the frozen deterministic Push scene; the blue marker ball, target ball, floors and goal are visible in the rendered image.
- **Input → output**: PNG image + tool list → text placement
- **Budget**: native 15; agent wall-clock 600 s; one episode, reset budget 0.
- **Scoring**: 100 if the target reaches the goal (goal_hit) after moving, at least 1 valid tool placement is made, and no invalid/blocked placement occurs; else 0.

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

Exam-specific native parameters: `CreateLevelPush_Det-v0, curated 19-tool inventory, 15 placements`.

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

Instance fields (frozen): `{"env_id": "CREATE-PushEasy", "family": "push-easy", "min_tools": 1, "native_env_id": "CreateLevelPush_Det-v0", "native_max_steps": 15, "observation_profile": "image-v1", "require_chain_order": false, "require_target_hit": true, "required_marker_goals": 0, "required_target_goals": 0, "tool_profile": "curated-v1"}`

## Demo status

Recorded with the repo adapter on the pinned clvrai/create checkout (gym==0.15.3, pymunk==5.5.0, pygame==2.5.2) in a local Linux container, the repo calibration controller: **11 placements**, success=1, goal_hit=1, target_hit=1, placed_tools=1, marker_goal_hits=0, target_goal_hits=0, invalid=0, blocked=0, native_done=False (run took 0.15 s). The audit frames are the live native CREATE rendered arena.

First recorded frame: step 1, action `1 0.6 -0.3`, goal_hit=0, placed_tools=1.

Last recorded frame: step 11, action `0 0.0 0.0`, goal_hit=1, placed_tools=1.


![recorded demo](demo-push-easy.png)

The PNG above is a contact sheet of the genuine recorded run rendered by the adapter frame()/recorded trajectory as a game-style board (state-only observations; authored display, not native game pixels).
