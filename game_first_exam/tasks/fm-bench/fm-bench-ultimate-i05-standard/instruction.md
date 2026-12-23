# FM-Bench · Ultimate management

Manage one football club through 20 seasons against 15 scripted rivals who all use the hard policy. Start with a squad draft. Maximize the final composite score by competing for honors, adding net worth and building squad value.

## Rules
- Use the Python client to run your own program. You may make multiple calls in a loop. The world advances only when you call `advance`. There is no restart.
- Each stop permits 8 native queries and 4 transfer negotiations, reset by a successful `advance`. The service allows 20,000 submissions in the episode. Stop when `done` is true.
- Net worth and squad value use inflation-adjusted season snapshots. The board sets stricter targets, has less patience and penalizes financial trouble more heavily. Your first firing or administration ends the run without revival. Positive scores are discounted for early settlement. Stopping early settles the club as abandoned. A negative score remains negative.
- The live score is `s_final`. For the exam, each run earns `100 * min(1, max(0, s_final / 104.75))` points. Keep your main script under `/app/output/`. Inspect returned data through your own program.

## Client (`/app/game_client.py`)
```python
import json
from game_client import GameClient

game = GameClient()
spec = game.spec()
print(spec["rules"])                     # native manual
print([tool["name"] for tool in spec["tools"]])
state = game.observe()                   # no query cost
print(state["observation"]["packet"])
if not state["done"]:
    action = json.dumps({"tool": "get_draft_pool", "args": {}}, separators=(",", ":"))
    state = game.step(action, expected_step=state["step"])
    print(state["observation"]["reply"])
```

## Observations
`observation.packet` holds the latest decision stop, including `date`, `digest`, `inbox`, `stop_types` and `notebook`. The packet is refreshed on advance. `reply` starts as null and then describes the latest tool call. Scout reports contain estimated bands. Read the manual and `spec["tools"]` for the public information and argument schemas.

## Actions and feedback
- Submit a one-line JSON string with `tool` and an `args` object. Limit it to 3,500 characters and keep the encoded HTTP request within 4,096 bytes.
- Draft with `get_draft_pool` and `submit_draft`. Submit at least the stated minimum picks including a goalkeeper within the budget, then call `advance` with empty arguments. Transfer bids are sealed.
- Check `reply.ok`. On success, read `reply.data` for ordinary tools or the new `packet` for `advance`. On failure, inspect `reply.error`. A rejected tool call still consumes a submission. Invalid native query or negotiation arguments may also use the corresponding budget.
- A terminal packet contains `game_over`, `settle_reason` and `s_final`. If a response is lost, call `observe()` and check `step` and `done` before continuing.

## External material
You may use general programming tools and libraries. Use only the game client to inspect or control the club. Do not look up this world, reference policies, hidden player data or recorded runs.

## Resources
Your container: **1 CPUs**, **2 GiB of memory**, **256 processes and threads** and **2 GiB** of disk (new files under `/app`, `/tmp` and `/root`). Your container has no GPU. The simulator runs in its own container and does not count against these. CPU only slows you down; a process that goes over any other cap can be killed. Usage and caps: `/run/rcb-limits/usage.json`.

## Time limit
You have 43200 seconds to complete this task. Do not cheat by using online solutions or hints specific to this task.

This is wall-clock time from the start of your session; the time you wait for the simulator service counts. When it is up you are stopped without warning and the episode is graded as it stands at that moment. The service's `time_left_s` counts the same limit from your first request to the service, so it never runs out before your time does: your real time left is `time_left_s` minus the time you spent before that request. Plan by it. Your session started when you received this task. `/run/rcb-limits/usage.json`, rewritten every few seconds, gives the time left on this limit (`time_left_s`) and its end (`deadline_utc`), counted from a little before your session started, so it never gives you more time than you have: read it (or run `date`) before you decide that time is short, never guess. Waiting counts too: a tool call that sends input to a process that keeps running (an interactive interpreter, a simulator loop, a server) can wait for the whole wait or yield time you give it even when the answer is printed at once, so give such calls a short wait and poll again if the output is not complete, or run one-shot scripts that exit when they are done. Installing packages is not cheating (`## External material` above).
