# LLM4CardGame · doudizhu-farmer · 500-hand match

You control both farmer seats against a rule-controlled landlord in 500 scheduled DouDizhu hands. A hand ends as soon as the landlord or either farmer has no cards.

## Rules
- Write a control program using GameClient; it may process multiple actions and hands in one execution. Keep its main script at `/app/output/gen.py`.
- There is no reset, undo, reseed or choice of deal. The next scheduled hand starts automatically after a hand ends. Stop when the outer `done` is true.
- Only use the acting seat information returned by the client. Observations reach your program, not your context automatically; print or inspect what you need.
- At most 250,000 accepted controlled decisions are available for the entire match. Both sides wait between requests. See the separate wall-clock limit below.

## Game and scoring
The deck has four of each rank 3–A and 2, plus two jokers. The landlord starts with 20 cards and each farmer with 17. The landlord leads. Play a legal combination stronger than the previous non-pass play, or pass when permitted. Two consecutive passes return the lead to the last non-pass player. There is no bidding phase.

The primary score is your controlled side's wins divided by 500. Native utilities (+/-2 for the landlord, +/-1 for the farmer side) are recorded separately. Bomb multipliers do not change the win-rate metric. A match is complete only after all 500 hands finish; outer `done` can also indicate a budget or time cutoff. Unfinished matches retain completed hand results but do not supply a completed paper-protocol score.

## Client (`/app/game_client.py`)
```python
from game_client import GameClient
game = GameClient()
obs = game.observe()                         # read without advancing the match
print(obs["step"], obs["done"])
if not obs["done"]:
    match = obs["observation"]
    data = match["game"]
    print(match["hands_completed"], match["total_hands"], match["last_result"])
    print(data)                              # your current seat's information
    print(data["legal_actions"])
    # Syntax example only: replace this choice with your policy.
    action = data["legal_actions"][0]
    obs = game.step(action, expected_step=obs["step"])
```

## Observations
`hand_index` identifies the active scheduled hand; `hands_completed` counts finished hands and `total_hands` is 500. `last_result` is null initially, then reports the most recently completed hand's native payoff, score and win flag. `game` is the acting seat's observation.

`player_position` identifies the seat you must act for now. `player_hand_cards` is that seat's hand. `other_hand_cards` is the undivided union of the other two hands, not their separate allocations. `last_move`, `played_cards`, `num_cards_left_dict`, `bomb_num` and `card_play_action_seq` provide public play history and counts. No separate opponent hands are exposed.

When a hand ends before the match ends, the next response contains the next hand and an updated last_result. At final termination, the last hand's state is retained and legal_actions is empty. Incomplete matches are not automatically resumed or replayed.

## Actions and feedback
An opponent can rarely finish a hand before your first turn. Then the only outer action is `continue`, which acknowledges and scores that genuine outcome before the next scheduled hand. It is not a native game move or permission to discard a hand.

Submit an exact JSON-array string from `legal_actions`, such as `"[3,3]"`; `"[]"` means pass. Card ranks are 3–14 for 3–A, 17 for 2, 20 for the small joker and 30 for the big joker. Only combinations listed now are allowed. In the farmer match, read player_position each turn; the two farmer hands are observed separately as those seats act, and your program may retain its own memory.

Each accepted step executes one controlled decision and all intervening rule/random opponent actions. It returns one new snapshot. The outer step counter counts controlled decisions across the match, not native moves or hands. An illegal current action is rejected without advancing the game or random generators; observe again before retrying. If a response is lost, observe before choosing another action. Keep using the returned step number. The server reports done, steps_remaining and time_left_s in seconds. No score file is required; grading uses the live match.

## External material
The network is open. You may install packages and consult public game rules or programming references. Do not obtain the running server's private seed, hidden hands or reference policy from its files or processes.

## Resources
Your container: **2 CPUs**, **2 GiB of memory**, **256 processes and threads** and **4 GiB** of disk (new files under `/app`, `/tmp` and `/root`). Your container has no GPU. The simulator runs in its own container and does not count against these. CPU only slows you down; a process that goes over any other cap can be killed. Usage and caps: `/run/rcb-limits/usage.json`.

## Time limit
You have 14400 seconds to complete this task. Do not cheat by using online solutions or hints specific to this task.

The wall-clock budget includes service startup, planning, waiting and tool execution. At the cutoff, the live episode is sealed and graded as it stands. The client's `time_left_s` reports seconds left, capped by the session monitor's conservative deadline in `/run/rcb-limits/usage.json`. Harbor enforces the cutoff even if you have not called the client yet. Waiting counts too: a tool call that sends input to a process that keeps running (an interactive interpreter, a simulator loop, a server) can wait for the whole wait or yield time you give it even when the answer is printed at once, so give such calls a short wait and poll again if the output is not complete, or run one-shot scripts that exit when they are done. Installing packages is not cheating (`## External material` above).
