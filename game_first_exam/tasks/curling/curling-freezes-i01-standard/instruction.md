# Curling Simulator · freezes

Choose a broom line, turn and weight, hold the charge, release the stone and sweep while it travels. The game runs its live 120 Hz loop. Each frame lasts 1/120 second of simulated time. You can request one frame at a time or hold a control for several frames.

Earn gold on freeze-01 and gold on freeze-03. Each drill allows one attempt. You have 64 actions. The two shots are graded independently by the best medal earned across retries. No medal, bronze, silver and gold are worth 0, 1, 2 and 4 points. Each drill earns half the ratio of its points to its goal, capped at half the task score. Progress is retained at the limit.

## Rules and controls

Each command costs one decision. Reaching the target medal or using the last attempt advances to the next drill. A retry restores the original stone layout. Ice wear carries over between attempts and drills. Only settled deliveries count. A limit during travel preserves previous scores.

| Command | Effect |
|---|---|
| `aim X` | In aim or charge-ready, click the broom line X millimetres from centre. Use a signed decimal with up to four digits before the point and six after. Values are clamped to ±2208.25 mm. |
| `left`, `right` | Move the broom by 80 mm. |
| `weight guard`, `weight draw`, `weight freeze`, `weight takeout`, `weight peel` | Select the native weight preset. |
| `spin 1`, `spin -1` | Curl toward positive or negative x. |
| `arm` | Tap Space in aim to enter charge-ready. |
| `charge N` | In charge-ready, press and hold Space for 0 to 999 frames. In power, keep holding. Charge starts at 0.45 and changes by 0.8 per simulated second, reversing at 1 and 0.08. |
| `wait N`, `cancel` | Before travel, wait 1 to 999 frames for the preview or meter to update. During power, cancel charging with Escape. |
| `release` | In power, release Space. Speed is `preset * (0.6 + 0.75 * charge)` in metres per second. |
| `sweep N`, `coast N` | During travel, hold Space or let the stone slide for 1 to 9999 frames. The command stops early if the stones settle. Switch freely between sweeping and coasting. |

Use whole frame counts and separate words with one space. Only timed controls advance the physics. Each new setup receives one initialization frame. A command unavailable in the current phase leaves the state unchanged and sets `applied` to false. After release the broom, spin and weight cannot change the stone already in motion.

## Observations and medals

`sheet` gives the drill ID, event, target, goal, thresholds, control settings and phase. Its `preset` is the selected speed. The `preview` samples the game's periodically updated guide line. During travel, `path` samples the actual throw and `travel_frames` counts frames since release. Positions and observed aim use metres, with x positive to the right and y increasing down the sheet. The house has centre (0, tee) and radius `house`. The hog and back lines are y coordinates. Stones have radius 0.145 m. The red delivered stone appears last, after any setup stones. Opponents are yel. Removed stones are out of play.

`last` is null until the first settlement, then gives the result, sampled path, final stones, contact flag `touch` and short delivery flag `hogged`. The current drill starts at 1. `attempts_left` includes an ongoing throw. `score` ranges from zero to one. Lower metrics win, with inclusive thresholds. Let d be the delivered stone's final distance from the target in metres.

- `freeze-01` scores d, plus 0.75 if the centre distance to the first setup stone exceeds 0.31175 m and 0.5 if out of play. Gold, silver and bronze limits are 0.12, 0.24, 0.42, respectively.
- `freeze-03` scores d, plus 0.75 if the centre distance to the first setup stone exceeds 0.31175 m and 0.5 if out of play. Gold, silver and bronze limits are 0.16, 0.28, 0.48, respectively.

## Client

Write and run a program using the public Python client. The game waits between calls. Each accepted request advances one decision. You cannot reset. Check `steps_remaining` and `time_left_s`. Stop on `done`.

```python
from game_client import GameClient

game = GameClient()
spec = game.spec()
state = game.observe()
print(spec["action_schema"], state["observation"])
# Choose a valid action string before advancing.
# state = game.step(action, expected_step=state["step"])
```

Requests including JSON escaping must fit 4096 bytes. After a lost response, call `observe()` before sending another command.

## External material
The network is open. You may install packages (pip, apt), and you may search for, download and use public tools, robot models and pretrained controllers: finding existing work and adapting it to this task is encouraged. Say in your notes what you used. You may read anything installed in your container, this benchmark's own source code included. The one thing not to look up is a ready-made solution to this exact task, such as this benchmark's reference solutions. This is an honour rule; trials are reviewed.

## Resources
Your container: **1 CPUs**, **1 GiB of memory**, **256 processes and threads** and **2 GiB** of disk (new files under `/app`, `/tmp` and `/root`). Your container has no GPU. The simulator runs in its own container and does not count against these. CPU only slows you down; a process that goes over any other cap can be killed. Usage and caps: `/run/rcb-limits/usage.json`.

## Time limit
You have 65 seconds to complete this task. Do not cheat by using online solutions or hints specific to this task.

The wall-clock budget includes service startup, planning, waiting and tool execution. At the cutoff, the live episode is sealed and graded as it stands. The client's `time_left_s` reports seconds left, capped by the session monitor's conservative deadline in `/run/rcb-limits/usage.json`. Harbor enforces the cutoff even if you have not called the client yet. Waiting counts too: a tool call that sends input to a process that keeps running (an interactive interpreter, a simulator loop, a server) can wait for the whole wait or yield time you give it even when the answer is printed at once, so give such calls a short wait and poll again if the output is not complete, or run one-shot scripts that exit when they are done. Installing packages is not cheating (`## External material` above).
