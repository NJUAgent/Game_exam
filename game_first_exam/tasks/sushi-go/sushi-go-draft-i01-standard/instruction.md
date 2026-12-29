# Sushi Go!

**Task.** Draft at a three-seat table, with two opponents contesting the same scoring sets. Control seat 1 and win the match with the game client.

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
`hand` lists your current cards. `tableaus` gives the face-up played cards by seat for this round, plus puddings retained from earlier rounds.
`puddings` counts each seat's puddings across all rounds so far, and `scores` gives its running score.
In `hand` and `tableaus`, `Maki`, `Maki-2` and `Maki-3` mean one, two and three icons.
Action labels use plain `Maki`; read the bracketed zero-based hand index to find the icon count. Other players' current picks and hands are not supplied.

Each of three rounds, players choose from their hands together, reveal their selections and pass the remaining
hands to the previous seat (seat 0 passes to the last seat). Tempura pairs score 5, sashimi triples 10, and dumplings score 1/3/6/10/15 for 1–5, then 5 more per additional dumpling.
Egg, salmon and squid nigiri score 1/2/3; wasabi triples the next nigiri used with it.
Chopsticks can be exchanged for a second pick on a later turn when listed as available.
At round end, the most Maki icons earn 6 points. A unique leader allows second place to earn 3.
Zero icons earn nothing. Split tied awards in whole points, discarding any remainder.
At game end puddings score +6 for most and −6 for fewest, splitting ties; equal counts across all seats score nothing. Two-player games omit the penalty.
Total score determines the winner, with puddings used to break score ties.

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
You have 600 seconds to complete this task. Do not cheat by using online solutions or hints specific to this task.

Native environment initialization finishes before the session monitor starts. The budget includes planning, tool execution and waiting after initialization. At the cutoff, the live episode is sealed and graded as it stands. The client's `time_left_s` is capped by the session monitor's conservative deadline in `/run/rcb-limits/usage.json`. Harbor enforces the cutoff even if you have not called the client yet. Waiting counts too: a tool call that sends input to a process that keeps running (an interactive interpreter, a simulator loop, a server) can wait for the whole wait or yield time you give it even when the answer is printed at once, so give such calls a short wait and poll again if the output is not complete, or run one-shot scripts that exit when they are done. Installing packages is not cheating (`## External material` above).
