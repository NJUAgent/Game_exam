# LLM4CardGame · no-limit-holdem · 1000-hand match

You control seat 0 against a uniform-random legal opponent in 1000 scheduled native no-limit-holdem hands. Complete the match and maximize your mean native payoff.

## Rules
- Write a program using GameClient; it may process multiple actions and hands in one execution. Keep its main script at `/app/output/gen.py`.
- No reset, undo, reseed or choice of deal is available. The next scheduled hand follows a finished hand automatically. Stop when the outer `done` is true.
- Use only the observations returned by the client. These reach your program; print or inspect what you need.
- The match permits at most 250,000 accepted client decisions. The game waits between requests. See the wall-clock limit below.

## Game and scoring
Two players each start with 100 chips and two private cards. Up to five shared cards are dealt over four betting stages. The best five-card poker hand wins at showdown; folding concedes the hand. This native environment uses discrete betting sizes.


The primary score is mean native payoff over all 1000 completed hands, including losses and ties. This is not a binary win rate. A completed match is distinct from a won hand. An unfinished match retains its results but has no completed scheduled-protocol score.

## Client (`/app/game_client.py`)
```python
from game_client import GameClient
client = GameClient()
obs = client.observe()                       # reads do not advance the game
if not obs['done']:
    match = obs['observation']
    data = match['game']
    print(match['hands_completed'], match['total_hands'], match['last_result'])
    print(data['state'], data['legal_actions'])
    # Syntax example only: select your own policy's legal action.
    obs = client.step(data['legal_actions'][0], expected_step=obs['step'])
```

## Observations
`hand_index` identifies the active hand; `hands_completed` counts completed hands and `total_hands` is 1000. `last_result` is initially null, then records the last hand's native payoff and score, payoff vector, controlled seat, positive-payoff flag and native step count. `game` contains the seat-specific state and legal actions.

`player_id` is your fixed seat. `state` contains the fields described below; `legal_actions` contains exact strings you can submit at the current step. `action_history` contains public `[seat, action]` pairs, including opponent actions. It does not include opponents' drawn card identities.

`hand`, `public_cards`, `my_chips`, `all_chips`, `stakes` (remaining stacks), `pot`, `stage` and `current_player` are native public/player fields. Cards use suit S/H/D/C and rank A/2–9/T/J/Q/K.

At termination, `state` retains your last decision snapshot; `legal_actions` becomes empty, `action_history` is updated, and `terminal_payoff` contains your final payoff. Terminal `state` is not a fresh final-board observation.


The next hand normally appears immediately when the previous one ends. If the opponent finishes a hand before your first turn, its final state is empty and the only outer action is `continue`: acknowledge that genuine outcome so it is scored and the next scheduled hand begins. It never replaces or discards the deal. This acknowledgement counts against the client decision budget but is not a native game move.

## Actions and feedback
`FOLD`, `CHECK_CALL`, `RAISE_HALF_POT`, `RAISE_POT`, `ALL_IN`, when present in `legal_actions`. Raises use the native pot-based amount; arbitrary amounts are not accepted.


Submit an exact string from the current `game.legal_actions`. `continue` is accepted only for the already finished hand described above. A step executes one controlled action and intervening random-opponent moves, or that explicit acknowledgement. It returns one new snapshot. Current-state illegal actions do not advance the game or RNG. If a response is lost, observe before choosing another action. Use the returned outer step number; it counts client decisions, not all native moves. `done`, `steps_remaining` and `time_left_s` describe the outer match. No score file is required; grading uses the live match.

## External material
The network is open. You may install packages and consult public game rules or programming references. Do not obtain the running server's private seed, hidden hands or opponent RNG from its files or processes.

## Resources
Your container: **2 CPUs**, **2 GiB of memory**, **256 processes and threads** and **4 GiB** of disk (new files under `/app`, `/tmp` and `/root`). Your container has no GPU. The simulator runs in its own container and does not count against these. CPU only slows you down; a process that goes over any other cap can be killed. Usage and caps: `/run/rcb-limits/usage.json`.

## Time limit
You have 14400 seconds to complete this task. Do not cheat by using online solutions or hints specific to this task.

The wall-clock budget includes service startup, planning, waiting and tool execution. At the cutoff, the live episode is sealed and graded as it stands. The client's `time_left_s` reports seconds left, capped by the session monitor's conservative deadline in `/run/rcb-limits/usage.json`. Harbor enforces the cutoff even if you have not called the client yet. Waiting counts too: a tool call that sends input to a process that keeps running (an interactive interpreter, a simulator loop, a server) can wait for the whole wait or yield time you give it even when the answer is printed at once, so give such calls a short wait and poll again if the output is not complete, or run one-shot scripts that exit when they are done. Installing packages is not cheating (`## External material` above).
