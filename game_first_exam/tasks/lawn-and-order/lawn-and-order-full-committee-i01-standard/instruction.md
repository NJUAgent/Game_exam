# Lawn and Order

**Task.** Build matching sets in a full six-home neighborhood. Control seat 2 and win the match with the game client.

## Rules

- Play one match against built-in opponents. Your Python program can call the client in a loop. Print the observations you need to inspect. There is no reset.
- A native win scores 100. A draw, loss or unfinished match scores 0.
- The client allows up to 160 accepted actions. A native win on the last allowed action still counts. No file submission is required.

## Client

```python
from game_client import GameClient

client = GameClient()
print(client.spec())  # Action format and budget
result = client.observe()  # Read without advancing the game
view = result["observation"]
print(view)
# With a chosen ID from view["legal_actions"], call
# result = client.step(chosen_id, expected_step=result["step"])
```

## Observations

Seats, `round` and `tick` use zero-based native indices. `phase` names the current phase.
`hand` and `lawns` describe objects as Type / Colour / Feature, with lawns indexed by seat.
`tips` shows the two Insider Tips you can read. One rule per seat is set aside
as a tip shared by two neighbors; those cards cannot be revealed this round. `revealed_rules` contains the rules in force this round.
`citations`, `citation_limits`, `status`, `goodwill` and `track_scores` are indexed by seat.
Track scores are ordered Type, Colour, Feature. `target` is the target on each track.

All active players choose an object simultaneously. Revealed rules issue citations for forbidden attributes
on lawns. Each newly revealed ban cites every matching object on each active lawn; existing bans also
cite newly played objects. The limit is the number of objects on your lawn, plus 1 for goodwill and
minus 1 for Zero Tolerance. When a player exceeds their citation limit, their round scores nothing and they earn goodwill
for the next round. After a card reveal, choose Continue to draw and play again, or Pass to keep your lawn
safe for the rest of the round. Emergency Session reveals two additional rules, Administrative Error has
no effect and Zero Tolerance lowers the citation limit. Within each track, matching groups of 2, 3, 4, 5
or 6+ objects earn 1, 2, 4, 7 or 10 points. Players reaching the target on all three tracks qualify for the
win, with the highest total breaking the tie among qualifiers. At the 30-round limit, the highest overall
total wins if nobody qualified. A tie for the best eligible total is a draw.

## Actions and feedback

Submit the string `id` of an entry in `legal_actions`. The `label` describes that choice.
IDs apply only to the current decision. Each accepted `step` makes one choice and returns the next
observation after any intervening native opponent actions. Read the legal list again before choosing.
If a request fails, call `observe()` to check the current step before resubmitting. Invalid actions do not advance play.

Stop when `done` is true. At native termination the observation shows `scores` and `results` for every seat.
Your win is `WIN_GAME` at index `seat`. A budget stop can set `done` before a native result is available.
`step` counts accepted decisions, not native ticks. `steps_remaining` is the unused action budget.
The board waits for your input; the wall clock keeps running.

## External material
You may install packages, read installed code, and use public tools and pretrained controllers. Note any external resources used. Do not look up or download a ready-made solution to this exact task, including reference solutions. Network access is open.

## Resources
Your container: **1 CPUs**, **1 GiB of memory**, **256 processes and threads** and **2 GiB** of disk (new files under `/app`, `/tmp` and `/root`). Your container has no GPU. The simulator runs in its own container and does not count against these. CPU only slows you down; a process that goes over any other cap can be killed. Usage and caps: `/run/rcb-limits/usage.json`.

## Time limit
You have 1800 seconds to complete this task. Do not cheat by using online solutions or hints specific to this task.

Native environment initialization finishes before the session monitor starts. The budget includes planning, tool execution and waiting after initialization. At the cutoff, the live episode is sealed and graded as it stands. The client's `time_left_s` is capped by the session monitor's conservative deadline in `/run/rcb-limits/usage.json`. Harbor enforces the cutoff even if you have not called the client yet. Waiting counts too: a tool call that sends input to a process that keeps running (an interactive interpreter, a simulator loop, a server) can wait for the whole wait or yield time you give it even when the answer is printed at once, so give such calls a short wait and poll again if the output is not complete, or run one-shot scripts that exit when they are done. Installing packages is not cheating (`## External material` above).
