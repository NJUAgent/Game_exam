# Balatro · ion

Play one Plasma Deck run on Black Stake. Earn increasing credit across 24 blinds. Clear the Ante 8 boss for full credit.

## Rules and controls

The Plasma Deck balances chips and multiplier before scoring and doubles base blind targets. Small blinds pay no base reward. Targets rise faster than on White Stake. Eternal Jokers can appear and cannot be sold or destroyed.

Play a continuous Plasma Deck run on Black Stake. Each ante has a small blind, a big blind and a boss blind. Every blind must be played, with the same run and inventory carried forward. The opening small blind is selected for you. Each blind has its own chip target. Read the current boss effect before planning. A failed blind ends the run.

The observation includes state, zero-based hand positions, card effects, money, jokers, consumables, hand levels, blinds, target, round resources and the current shop or pack when open. See actions for available verbs. Use play I J ... or discard I J ... for one to five distinct hand indices. At ROUND_EVAL use cash_out. In SHOP use buy card I, buy pack I, buy voucher I, sell joker I, sell consumable I, reroll or next_round. Use select at BLIND_SELECT. In an opened pack use pack I or pack skip. Use use I for consumable I. For targeted consumables or pack cards append the target hand indices. Invalid choices consume a decision. There is no reset. You win immediately after clearing the last required boss. The 24-blind run also requires the native win flag.

After n cleared blinds your score is (2 ** (n / 6) - 1) / 15. Each successive blind is worth more. A given blind type pays twice as much two antes later. For example, 12, 21, 23 and 24 clears earn about 20%, 68.76%, 88.36% and 100%. A loss, time limit or decision limit keeps earned credit. Skipping a blind is unavailable.

## Client

Write and run a program using the public Python client. The game waits between calls. Each accepted request advances one decision. You have 480 decisions and cannot reset. Check `steps_remaining` and `time_left_s`. Stop on `done`.

```python
from game_client import GameClient

game = GameClient()
spec = game.spec()
state = game.observe()
print(spec["action_schema"], state["observation"])
# Choose a valid action string before advancing.
# state = game.step(action, expected_step=state["step"])
```

Requests including JSON escaping must fit 4096 bytes. After a lost response, call `observe()` before sending another command.

## External material
The network is open. You may install packages (pip, apt), and you may search for, download and use public tools, robot models and pretrained controllers: finding existing work and adapting it to this task is encouraged. Say in your notes what you used. You may read anything installed in your container, this benchmark's own source code included. The one thing not to look up is a ready-made solution to this exact task, such as this benchmark's reference solutions. This is an honour rule; trials are reviewed.

## Resources
Your container: **1 CPUs**, **1 GiB of memory**, **256 processes and threads** and **2 GiB** of disk (new files under `/app`, `/tmp` and `/root`). Your container has no GPU. The simulator runs in its own container and does not count against these. CPU only slows you down; a process that goes over any other cap can be killed. Usage and caps: `/run/rcb-limits/usage.json`.

## Time limit
You have 600 seconds to complete this task. Do not cheat by using online solutions or hints specific to this task.

This is wall-clock time from the start of your session; the time you wait for the simulator service counts. When it is up you are stopped without warning and the episode is graded as it stands at that moment. The service's `time_left_s` counts the same limit from your first request to the service, so it never runs out before your time does: your real time left is `time_left_s` minus the time you spent before that request. Plan by it. Your session started when you received this task. `/run/rcb-limits/usage.json`, rewritten every few seconds, gives the time left on this limit (`time_left_s`) and its end (`deadline_utc`), counted from a little before your session started, so it never gives you more time than you have: read it (or run `date`) before you decide that time is short, never guess. Waiting counts too: a tool call that sends input to a process that keeps running (an interactive interpreter, a simulator loop, a server) can wait for the whole wait or yield time you give it even when the answer is printed at once, so give such calls a short wait and poll again if the output is not complete, or run one-shot scripts that exit when they are done. Installing packages is not cheating (`## External material` above).
