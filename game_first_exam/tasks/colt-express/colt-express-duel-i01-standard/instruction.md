# Colt Express

**Task.** Plan a five-round heist against one bandit on the shortest train. Control seat 0 and win the match with the game client.

## Rules

- Play one match against built-in opponents. Your Python program can call the client in a loop. Print the observations you need to inspect. There is no reset.
- A native win scores 100. A draw, loss or unfinished match scores 0.
- The client allows up to 250 accepted actions. A native win on the last allowed action still counts. No file submission is required.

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
`hand` contains your action card types. `characters`, `bullets_left` and `loot_types` are indexed by seat.
`train` lists cars by `id`, each with player seats inside and on the roof, the Marshal flag and loot types in
each location. Loot values and opponent hands are hidden. `planned` lists queued cards in execution order, next first;
an unseen card shows `{"card": "hidden"}`. You can see your own face-down cards.
`round_schedule` lists `NormalTurn`, `HiddenTurn`, `DoubleTurn` (two choices in succession per player)
or `ReverseTurn` (reverse seat order). `turn_type` is the current or last programmed turn.
`hidden_turn` means a card you play now will be face down: on a hidden turn, or for Ghost
on the first turn of a round.

During planning, play an action card or draw up to three cards. In execution, the queue resolves in order. Legal choices can specify the target,
destination or loot type. A card with no valid effect is skipped by the engine. The Marshal makes bandits
in his car move to the roof and adds a bullet card. Shooting adds a bullet to an opponent's deck and
counts toward a $1,000 top-shooter bonus. Punching can displace an opponent and make them drop loot.
Gems are worth $500, strongboxes $1,000 and purses vary. The native result includes bonuses and breaks
score ties by fewest bullets received.

`round_event` takes effect after execution. `None` has no effect. The locomotive is the last car;
the caboose is the first.

- `AngryMarshall`: shoot everyone on the Marshal's roof, then move him one car toward the caboose if possible.
- `Braking`: roof riders move one car toward the locomotive if possible. `SwivelArm`: sweep them to the caboose.
- `PassengerRebellion`: everyone inside receives a bullet. `TakeItAll`: add a strongbox in the Marshal's car.
- `Hostage`: bandits inside or atop the locomotive gain $250. `PickPocket`: a lone bandit on a level can take a purse there.
- `MarshallsRevenge`: bandits on the Marshal's roof lose their highest-value purse, if any.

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
