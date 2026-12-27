# VGC · gen9championsvgc2026regma

You control two active Pokémon at a time. Each side has a fixed team roster. You choose two leads and two reserves during team preview.

**Task.** Win one VGC doubles battle against the LLM policy (`llm`). Use the Python client to select your four team members and play both slots.

The opponent uses DeepSeek Flash through a private service. Waiting for its decisions, including the four draft picks, counts against your time. Use the game client only. For each submission, pass a unique `request_id` to `game.step`. If the connection closes before the reply arrives, retry with exactly the same action, expected step and request ID so the server can return the original result without playing twice.

## Rules
- **Drive the battle with a program.** Use the Python client to read observations and submit actions. Your program may run many turns in a loop.
- **No reset or undo.** You get one episode. Stop submitting actions when `done` is true.
- **Choose four of six before each battle.** During `select_leads` pick your first two active members in order. During `select_reserves` pick the two backups. Use the displayed 1-based team indices. Each choice must be distinct. Each completed pair updates `team_order`. Your opponent drafts independently.
- **Two submissions per decision.** Choose slot 0 first. Read the new legal list before choosing slot 1. The same teammate cannot switch into both positions. A forced replacement may leave the turn number unchanged. If only the opponent acts, submit the listed pass for each slot.
- The service records your live episode and grades it. Leave your main control script at `/app/output/gen.py` for the record.
- **Nothing is put into your context automatically.** Observations come back as JSON in a Python dictionary. What you print, inspect and store is your code's decision.

## Scoring
Win the battle to earn **100 points**. A loss, draw or unfinished battle earns **0 points**. The primary win metric is 1 for a win and 0 otherwise. No points are awarded just for selecting a team. Only native battle wins count.

## Client (`/app/game_client.py`)
```python
from game_client import GameClient

game = GameClient(request_timeout=600)
spec = game.spec()                         # interface settings and action grammar
print(spec["action_schema"])               # the accepted action format for this task
print(spec["opponent"])                    # the fixed native opponent

obs = game.observe()                       # current snapshot without spending a turn
print(obs["step"], obs["done"])            # accepted submissions so far and whether the episode ended
if not obs["done"]:
    data = obs["observation"]["observation"]              # battle state serialized as JSON
    print(data)                            # inspect the fields you need

    # One legal submission. Read the returned list again before the next one.
    choice = data["available_actions"][0].split(":")[0]
    obs = game.step(choice, expected_step=obs["step"], request_id=f"move-{obs['step']}")
```

### Observations
Read `obs["observation"]["observation"]` for the current battle.

- `phase` is `select_leads`, `select_reserves`, `battle`, `replacement`, `wait` or `finished`. `team` lists your roster in native order with `team_index`. `team_order` lists committed preview picks for the current battle. `opponent_team` lists known members sorted by species. An open sheet does not tell you which four were chosen.
- `active` and `opponent_active` show both slots. Empty slots are null. Each entry includes species, base species, HP fraction, status and counter, ability, item, types, Tera type, transformation, revealed and fainted flags, boosts, effect counters and known moves. Your entries also show stats, HP, max HP and `pp` by move ID as [current, maximum]. Values follow the engine's player view and can be unknown.
- `weather` and `fields` name effects. `weather_start` and `field_start` give start turns. `side_conditions` and `opponent_side_conditions` hold native start turns or layer counts for stackable hazards. `turn` is the Showdown turn. `force_switch`, `trapped`, `can_mega_evolve` and `can_tera` are per-slot flags.
- `slot` is 0 or 1. `pending` is the first choice while selecting slot 1. Use only the current `available_actions`, formatted as `"<index>: <order>"`. A known move or member may be unavailable.
- `game` starts at 1. `games_played` and `wins` count completed battles and victories. `won` and `lost` refer to the current battle, which changes automatically between games.

### Actions and feedback
Send one listed index as a decimal string. Slot 0 updates the pending choice. Slot 1 submits the pair. The inner `obs["observation"]["step"]` counts pairs, including two preview pairs per battle. Use the outer `obs["step"]` for `expected_step`, which counts accepted submissions. A stale or illegal submission raises `ValueError` without spending a step or clearing a pending choice. After a lost response, call `observe()` to check progress.

There is no extra action cap (`steps_remaining` is None). Observing does not advance the battle. The service reports seconds left in `time_left_s`. The native wrapper supplies no incremental reward, so cumulative return is zero. Stop when the episode ends (`done`) or time expires.

## External material
You may install packages, read installed code, and use public tools and pretrained controllers. Note any external resources used. Do not look up or download a ready-made solution to this exact task, including reference solutions. Network access is open.

## Resources
Your container: **1 CPUs**, **1 GiB of memory**, **256 processes and threads** and **2 GiB** of disk (new files under `/app`, `/tmp` and `/root`). Your container has no GPU. The simulator (`sim`) and `opponent` run in containers of their own and do not count against these. CPU only slows you down; a process that goes over any other cap can be killed. Usage and caps: `/run/rcb-limits/usage.json`.

## Time limit
You have 600 seconds to complete this task. Do not cheat by using online solutions or hints specific to this task.

Native environment initialization finishes before the session monitor starts. The budget includes planning, tool execution and waiting after initialization. At the cutoff, the live episode is sealed and graded as it stands. The client's `time_left_s` is capped by the session monitor's conservative deadline in `/run/rcb-limits/usage.json`. Harbor enforces the cutoff even if you have not called the client yet. Waiting counts too: a tool call that sends input to a process that keeps running (an interactive interpreter, a simulator loop, a server) can wait for the whole wait or yield time you give it even when the answer is printed at once, so give such calls a short wait and poll again if the output is not complete, or run one-shot scripts that exit when they are done. Installing packages is not cheating (`## External material` above).
