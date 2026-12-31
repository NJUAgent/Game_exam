# LLM4CardGame · UNO

You control seat 0 in one two-player UNO hand against a server-controlled opponent that samples uniformly from its legal actions. Use the Python client to observe your cards and public information, then play the hand to obtain a positive native payoff.

## Rules
- Write a program using the client; it may read, plan and execute multiple decisions in a loop. Keep the main script at `/app/output/gen.py`.
- You get one hand with no reset, undo or new deal. Stop when `done` is true.
- Use only the player information returned by the client. Opponent private cards and the undealt deck are unavailable.
- There are at most 512 accepted decisions by your seat. The world waits between requests; after your action the opponent acts until your next decision or the hand ends.
- Observations are returned to your program; print or inspect the parts you need through your tools.

## Game and scoring
Two players each start with seven cards. Play a card matching the current target color or trait, or a legal wild action. The first player to empty their hand wins. Skip, reverse and draw actions follow RLCard rules. Choose a currently legal action rather than assuming commercial UNO house rules.

The live hand earns `win_score = 1` if your native terminal payoff is positive, otherwise 0. Ties and unfinished hands earn 0. The terminal payoff is available as `terminal_payoff`; it is null before the hand ends. Reaching `done` does not by itself mean you won.

## Client (`/app/game_client.py`)
```python
from game_client import GameClient

game = GameClient()
print(game.spec()["reset_budget"])          # 0; spec lists all action names
obs = game.observe()                      # read without advancing either player
print(obs["step"], obs["done"])
if not obs["done"]:
    data = obs["observation"]
    print(data["state"], data["action_history"])
    print(data["legal_actions"])           # only these actions are legal now
    # Syntax example only: replace with an action selected by your strategy.
    action = data["legal_actions"][0]
    obs = game.step(action, expected_step=obs["step"])
    print(obs["step"], obs["done"], obs["observation"])
```

## Observations
`player_id` is your fixed seat. `state` contains the fields described below; `legal_actions` contains exact strings you can submit at the current step. `action_history` contains public `[seat, action]` pairs, including opponent actions. It does not include opponents' drawn card identities.

`hand` lists only your cards; `target` is the current target; `played_cards` is the native public discard history; `num_cards` gives hand sizes by seat. Colors r/g/b/y mean red/green/blue/yellow. Card labels include number cards, skip, reverse, draw_2, wild and wild_draw_4.

At termination, `state` retains your last decision snapshot; `legal_actions` becomes empty, `action_history` is updated, and `terminal_payoff` contains your final payoff. Terminal `state` is not a fresh final-board observation.

## Actions and feedback
Copy an exact string from `legal_actions`, such as a colored card action or `draw`. A wild action includes its selected color. Native `draw` may immediately play the drawn card; inspect the returned target and history.

Each successful `step()` counts one controlled-player decision, executes the opponent's intervening actions, and returns one new snapshot. `step` is a decision counter, not the number of all players' moves. The response also includes `done`, `steps_remaining` and `time_left_s` in seconds. If a response is lost, call `observe()` before deciding what to submit next. No result file is required; scoring uses the live hand.

## External material
The network is open. You may install packages and consult public game rules or programming references. Do not look up this task's reference actions, frozen deal or opponent random sequence. Source code does not grant access to the running server's private state.

## Resources
Your container: **1 CPUs**, **1 GiB of memory**, **256 processes and threads** and **2 GiB** of disk (new files under `/app`, `/tmp` and `/root`). Your container has no GPU. The simulator runs in its own container and does not count against these. CPU only slows you down; a process that goes over any other cap can be killed. Usage and caps: `/run/rcb-limits/usage.json`.

## Time limit
You have 600 seconds to complete this task. Do not cheat by using online solutions or hints specific to this task.

The wall-clock budget includes service startup, planning, waiting and tool execution. At the cutoff, the live episode is sealed and graded as it stands. The client's `time_left_s` reports seconds left, capped by the session monitor's conservative deadline in `/run/rcb-limits/usage.json`. Harbor enforces the cutoff even if you have not called the client yet. Waiting counts too: a tool call that sends input to a process that keeps running (an interactive interpreter, a simulator loop, a server) can wait for the whole wait or yield time you give it even when the answer is printed at once, so give such calls a short wait and poll again if the output is not complete, or run one-shot scripts that exit when they are done. Installing packages is not cheating (`## External material` above).
