# PTCG · ptcg-vs-llm-v1

You control Player 1 in a full Pokemon TCG match (the native ptcg-engine) against the expel LLM opponent. Both players independently draw a deck from the engine's preset deck pool (charizard_ex / gholdengo_ex / miraidon_ex / lugia_archeops / gardevori_ex), selected by the episode seed. The native engine runs one turn at a time; when it is your turn you choose one legal action, and the opponent's turns are played automatically for you.

**Task.** Win the match. Drive Player 1 with a program that reads each observation and submits one legal action index per decision, until `done` is true. You win when you take all prize cards, knock out all of the opponent's Pokemon, or the opponent decks out.

The opponent uses DeepSeek Flash through a private service. Five unscored warm-up games finish before the simulator becomes ready. ExpeL retains lessons and reusable decision rules. Waiting for its decisions during the scored game counts against your time. Use the game client only. For each submission, pass a unique `request_id` to `game.step`. If the connection closes before the reply arrives, retry with exactly the same action, expected step and request ID so the server can return the original result without playing twice.

## Rules
- **Drive the game with a program.** Use the Python client to read observations and execute actions. Your program may loop over turns.
- **One action per decision.** A turn can require several decisions. Each accepted action is one index into the observation's `available_actions` list (0-based). The opponent's turn is played for you automatically before control returns.
- **No reset or undo.** You get one episode. Stop submitting actions when `done` is true.
- **Action and time limits.** The service caps the episode at 1000 of your actions. See `## Time limit` for the separate wall-clock budget.
- The service records your live episode and grades it. Leave your main control script at `/app/output/gen.py` for the record.
- **Nothing is put into your context automatically.** Observations come back as JSON in a Python dictionary. What you print, inspect and store is your code's decision.

## Scoring
You earn **100 points** if the native engine declares you the winner (`winner` is `player1`) within the action and time limits. A loss or an episode that ends otherwise earns **0 points**. The primary win metric is 1 for a win and 0 otherwise.

## Client (`/app/game_client.py`)
```python
from game_client import GameClient

game = GameClient(request_timeout=600)
spec = game.spec()                         # interface settings
print(spec["action_schema"]["pattern"])    # a single action index, e.g. '0'

obs = game.observe()                       # current snapshot without spending an action
print(obs["step"], obs["done"])            # 0 False at the start of a live episode
if not obs["done"]:
    data = obs["observation"]["observation"]              # native game state (see below)
    print(data["turn_number"], data["self"]["hand_count"])
    print(data["available_actions"][:3])   # legal actions: '0: ...', '1: ...', ...

# if not obs["done"]:
#     obs = game.step("0", expected_step=obs["step"], request_id=f"move-{obs['step']}")   # play legal action index 0
#     print(obs["step"], obs["done"])
```

### Observations
`obs["observation"]["observation"]` is the native state serialized as JSON. Top-level keys include `turn` (string), `turn_number`, `timestep`, `stadium`, `self`, `opponent`, and `available_actions` (a list of `"<index>: <description>"` strings for the legal actions of your turn; empty during the opponent's turn). Each side (`self` / `opponent`) holds `active`, `bench`, `hand` (`null` for the opponent), `hand_count`, `deck_count`, `prize_count`, and `discard`. Cards carry at least `name`; Pokemon also carry `hp`, `energy`, and `attachment`.

### Actions and feedback
The game advances only on your actions. `step()` returns one updated snapshot with the same fields as `observe()` (`observation`, `step`, `done`, `steps_remaining` and `time_left_s`). `step` counts your accepted actions. During the opponent's turn the adapter auto-plays it and returns only when it is your turn again or the game ends.

Submit the index of one entry of `available_actions` as the action string. An out-of-range index, an action outside your turn, or a stale step raises `ValueError` without executing the action. If the step number is stale or the action response is lost, call `observe()` before choosing your next move.

## External material
You may install packages you need (pip, apt), and you may read anything installed in your container, the simulator's and this benchmark's own source code included. Please solve the task yourself: do not search the web for, or download, a ready-made solution to it, such as published or reference solutions, recorded demonstrations, or policies trained for it. This is an honour rule; trials are reviewed. The network reaches your model's API and the package registries (PyPI, Debian / Ubuntu archives) only.

## Resources
Your container: **1 CPUs**, **1 GiB of memory**, **256 processes and threads** and **2 GiB** of disk (new files under `/app`, `/tmp` and `/root`). Your container has no GPU. The simulator (`sim`) and `opponent` run in containers of their own and do not count against these. CPU only slows you down; a process that goes over any other cap can be killed. Usage and caps: `/run/rcb-limits/usage.json`.

## Time limit
You have 600 seconds to complete this task. Do not cheat by using online solutions or hints specific to this task.

Native environment initialization finishes before the session monitor starts. The budget includes planning, tool execution and waiting after initialization. At the cutoff, the live episode is sealed and graded as it stands. The client's `time_left_s` is capped by the session monitor's conservative deadline in `/run/rcb-limits/usage.json`. Harbor enforces the cutoff even if you have not called the client yet. Waiting counts too: a tool call that sends input to a process that keeps running (an interactive interpreter, a simulator loop, a server) can wait for the whole wait or yield time you give it even when the answer is printed at once, so give such calls a short wait and poll again if the output is not complete, or run one-shot scripts that exit when they are done. Installing packages is not cheating (`## External material` above).
