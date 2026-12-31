# Yu-Gi-Oh! · rl-three-decks

Win all three duels against the frozen recurrent policy using Blue-Eyes as its deck. You receive a different deck each duel. Deck names and seeds are hidden. Use one controller for the entire series. Meeting the objective earns 100 points. All other outcomes earn 0.

## Rules

- Write a program that controls the game using the Python client. It may make many calls per execution. Inspect the returned JSON in your program. Keep your controller at `/app/output/gen.py` for the record.
- You have one episode with no reset or undo. Complete 3 duels, with at most 2000 accepted decisions per duel (6000 total). A win on the last allowed decision counts. Reaching the decision limit without winning is a loss.
- The session has one shared time limit. Waiting consumes time without advancing the game. The next duel starts automatically in the same reply. You must finish the entire series even if the result appears decided.

## Client

```python
from game_client import GameClient

game = GameClient()
print(game.spec()["action_schema"])        # static request format
obs = game.observe()                       # query without taking a turn
if not obs["done"]:
    data = obs["observation"]
    print(data["legal_actions"])           # currently available indices
    index = data["legal_actions"][0]         # syntax example only
    obs = game.step(str(index), expected_step=obs["step"])
    print(obs["step"], obs["done"], obs["time_left_s"])
```

## Observations and actions

You play seat 0. Each decision chooses one integer from `data["legal_actions"]` as a decimal string. It indexes a row in `data["observation"]["actions_"]`. Opponent moves run automatically and do not spend your decisions. While play continues, `to_play` and `agent_seat` are both 0.

The native arrays use unsigned bytes. Two-byte numbers store the high byte first.

| Array | Shape | Contents |
| --- | --- | --- |
| cards_ | 160 × 41 | Padded card rows in zone order. Columns 2–5 give location, sequence, controller and position. Card identity may be masked. |
| global_ | 23 | Life point pairs at 0–3, turn and phase at 4–5, zone counts at 8–21 |
| actions_ | 24 × 12 | Card reference, two ID bytes, prompt type, action, finish, effect, phase, position, number, place and attribute |
| h_actions_ | 32 × 14 | Recent action history |
| mask_ | 160 × 14 | Native card feature masks |

`duel` is one-based. `duels_total`, `duels_required`, `duel_wins` and `completed_duels` track results. Each completed duel reports won (0 or 1) and steps. `steps_left` is the current duel's remaining budget. Only a seat 0 victory counts. Native rewards vary with duel length and, in self-play against the frozen policy, are relative to the acting seat.

## Feedback

`step()` returns the same fields as `observe()`. Read progress from the snapshot. There is no reward field in the live response. The top-level `step` counts accepted decisions across the episode. `steps_remaining` is null because limits apply within each game. Illegal indices are rejected without spending a decision. If a response is lost, call `observe()` to check progress before acting. Stop when `done` is true.

## External material
Work offline using the supplied game interface and installed tools. Do not use external services, hidden state, recorded solutions or pretrained policies.

## Resources
Your container: **1 CPUs**, **1 GiB of memory**, **256 processes and threads** and **2 GiB** of disk (new files under `/app`, `/tmp` and `/root`). Your container has no GPU. The simulator runs in its own container and does not count against these. CPU only slows you down; a process that goes over any other cap can be killed. Usage and caps: `/run/rcb-limits/usage.json`.

## Time limit
You have 1800 seconds to complete this task. Do not cheat by using online solutions or hints specific to this task.

Native environment initialization finishes before the session monitor starts. The budget includes planning, tool execution and waiting after initialization. At the cutoff, the live episode is sealed and graded as it stands. The client's `time_left_s` is capped by the session monitor's conservative deadline in `/run/rcb-limits/usage.json`. Harbor enforces the cutoff even if you have not called the client yet. Waiting counts too: a tool call that sends input to a process that keeps running (an interactive interpreter, a simulator loop, a server) can wait for the whole wait or yield time you give it even when the answer is printed at once, so give such calls a short wait and poll again if the output is not complete, or run one-shot scripts that exit when they are done. Installing packages is not cheating (`## External material` above).
