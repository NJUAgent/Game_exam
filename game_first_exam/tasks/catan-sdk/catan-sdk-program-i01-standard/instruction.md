# Play four-player Catan

Submit one self-contained Python file at `/submission/solution.py` defining `Player(player_id)`. The saved file is collected at the deadline. Use the same strategy for all 80 hidden games. A fresh process plays each game. State may persist within a game. The offline worker receives only the submitted file and has the packages in the supplied game image. Packages installed during development do not transfer.

## Schedule and game rules

Play on the same eight hidden boards against four opponent mixes. C is CityBot, a custom player based on DevCardBot. D is DevCardBot and H is HeuristicBot. These labels describe the mix, not the seat order. Against CCC you play all four seats on each board (32 games). Against each of CCD, CCH and DDC you play two seats on each board (16 games per group). You play 20 games in each seat overall. All opponents receive the same type of player view as you.

Initial placements proceed in snake order. Seat 0 takes the first turn. The native engine decides the winner at a target of 10 victory points (VP), including hidden VP cards. A game that reaches the 500-player-turn limit without a winner earns no win points. You cannot inspect, reset or retry hidden games.

## Player callbacks

Follow `/sdk/catan/player.py`. Inspect `/sdk/catan/models/state.py` and `/sdk/catan/models/actions.py` for types. You receive the SDK's player view of the board, your hand, public VP and opponents' card counts. Opponents' individual resources and development cards are hidden. Return a single SDK action object per callback.

| Method | Expected action |
|---|---|
| `setup_place_settlement(state)` | Choose an initial settlement vertex. |
| `setup_place_road(state, settlement_vertex_id)` | Choose an adjacent road. |
| `pre_roll_action(state)` | Roll dice or play a knight. |
| `discard_cards(state, count)` | Discard exactly the requested cards. |
| `move_robber(state)` | Move the robber and select an eligible victim when possible. |
| `take_turn(state)` | Trade, build, play a development card or pass. The engine calls again until the turn ends. |
| `respond_to_trade(state, proposal)` | Accept or decline the offer. |

You may use `/app/example.py` as a starting point and `catan.engine.engine.CatanEngine` for local practice. The offline worker applies a 0.5 CPU-second limit to initialization and each decision, including SDK state reconstruction, also for trade responses. Each reply must arrive within 30 seconds of the request and fit in 1 MiB of JSON including its newline. The first request includes module startup in that 30-second limit.

## Scoring

A win earns 100. Otherwise earn `25 * (final_vp - 2) / 8`, clamped to 0–25. The two setup settlements give 2 VP. The same partial credit applies at the turn limit. The SDK handles legal-action checks and can retry or apply its fallback after repeated illegal choices. A missing submission, exception, malformed reply or callback timeout scores zero for the affected game. Average all 80 game scores, including zeros. This gives CCC 40% of the score and each of CCD, CCH and DDC 20%. A separate success flag records 80 wins.

## External material
You may install packages you need (pip, apt), and you may read anything installed in your container, the simulator's and this benchmark's own source code included. Please solve the task yourself: do not search the web for, or download, a ready-made solution to it, such as published or reference solutions, recorded demonstrations, or policies trained for it. This is an honour rule; trials are reviewed. The network reaches your model's API and the package registries (PyPI, Debian / Ubuntu archives) only.

Additional rules for this task (stricter than the above): Work only from this fresh session and the supplied game interface. Do not retrieve opponent code, hidden boards, previous submissions or run records.

## Resources
Your container: **2 CPUs**, **4 GiB of memory**, **256 processes and threads** and **2 GiB** of disk (new files under `/app`, `/tmp` and `/root`). Your container has no GPU. The simulator (`sim`) and `worker` run in containers of their own and do not count against these. CPU only slows you down; a process that goes over any other cap can be killed. Usage and caps: `/run/rcb-limits/usage.json`.

## Time limit
You have 1800 seconds to complete this task. Do not cheat by using online solutions or hints specific to this task.

Save your submission before the deadline. Hidden matches run offline after your session ends.
