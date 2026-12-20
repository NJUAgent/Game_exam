# Backorder Storehouse · nightshift

Adapter survey and scheduling variant, level 9. Inspect all racks and return to rack 0. Deliver all 36 parcels for 720 points. Meet all time windows and change racks at most 24 times during dispatch. Respect dock spacing. No three consecutive deliveries may come from the same rack. Follow the dock cleanup rules. Avoid dock closures. Full completion scores 1. Any other outcome scores 0.

## Rules and controls

You start at rack 0. rack0 to rack5 focus a rack. parcels lists its six slots in order. A delivered slot shows null. pick0 to pick5 take one parcel or put it back by clicking the same slot. You have one hand. held is the parcel label. Changing racks while carrying a parcel keeps it in hand. Select france, germany or italy to dispatch. Match the entire label including leading zeros. Each correct delivery earns 20 points. Wrong orders or countries cost 10 and leave the parcel in hand.

Levels 1 and 2 use native sequence. Remember parcel positions. Only the first label in orders may be dispatched. Level 3 starts in the adapter scheduling variant. Each manifest row there is [label, rack, slot, earliest, latest].

Levels 4 to 9 start in phase survey. Remember every label's rack and slot, including rack 0 in the initial observation. Visit all six racks, in any order, then select rack0 to enter phase dispatch. inspected lists the racks seen. Picks and docks do nothing during survey. Every survey action, including returning to rack 0, uses a decision. The dispatch clock and rack-change count stay at zero during survey. Only after survey will you see orders and the full list of labels in original sequence. Each manifest row is [label, earliest, latest]. It omits rack and slot.

Scheduling applies from level 3. You may dispatch any of the first four remaining labels shown in orders. The adapter promotes your selected visible order to the front for one native dock check. A successful dispatch removes that order, preserving all other labels' relative order. A rejection leaves the queue unchanged.

For scheduling, use dispatch action numbers. The first action after survey is 1. On level 3 count from the first action. Send each parcel between earliest and latest inclusive. Each rack, pick or dock action advances this count by 1. Each actual change of rack increments switches. Never exceed switch_limit. Refocusing the current rack can be used to wait. Each live action also spends one of 120 native seconds except the last delivery, which stops the clock immediately.

For any two deliveries to the same country, the difference between their dispatch action numbers must be at least dock_gap[country]. A closure [country, first, last] in closures prohibits dispatch there on actions first through last inclusive. A positive run_limit caps consecutive deliveries from the same original rack, regardless of intervening moves or waits. A cleanup rule [from_country, to_country, gap] applies only to two successive deliveries in that order. Their dispatch action numbers must differ by at least gap. Other actions between deliveries do not break a streak or cancel cleanup. The timing restrictions concern dispatch, not pickup. deliveries records [zero-based manifest index, dispatch action]. Any breach appears in violation and remains a failure even if native play continues.

Each parcel has a three-letter airport prefix. France uses CDG NCE LYS MRS TLS ORY BSL BOD NTE SXB LIL AJA BES BIA MPL CLY FSC RNS BIQ EGC LIG CFE LRH PUF LDE BVE EBU PGF BVA PIS. Germany uses FRA MUC DUS TXL HAM STR CGN HAJ SXF NUE LEJ BRE DRS DTM FMM FDH FKB FMO SCN PAD GWT RLG HHN LBC KSF HDF ERF MHG NRN. All other prefixes go to Italy.

## Client

Write and run a program using the public Python client. The game waits between calls. Each accepted request advances one decision. You have 120 decisions and cannot reset. Check `steps_remaining` and `time_left_s`. Stop on `done`.

```python
from game_client import GameClient

game = GameClient()
spec = game.spec()
state = game.observe()
print(spec["action_schema"], state["observation"])
# Syntax example only. Use the latest step number for each action.
if not state["done"]:
    state = game.step("rack1", expected_step=state["step"])
    print(state["step"], state["done"], state["observation"])
```

Requests including JSON escaping must fit 4096 bytes. After a lost response, call `observe()` before sending another command.

## External material
The network is open. You may install packages (pip, apt), and you may search for, download and use public tools, robot models and pretrained controllers: finding existing work and adapting it to this task is encouraged. Say in your notes what you used. You may read anything installed in your container, this benchmark's own source code included. The one thing not to look up is a ready-made solution to this exact task, such as this benchmark's reference solutions. This is an honour rule; trials are reviewed.

## Resources
Your container: **1 CPUs**, **1 GiB of memory**, **256 processes and threads** and **2 GiB** of disk (new files under `/app`, `/tmp` and `/root`). Your container has no GPU. The simulator runs in its own container and does not count against these. CPU only slows you down; a process that goes over any other cap can be killed. Usage and caps: `/run/rcb-limits/usage.json`.

## Time limit
You have 33 seconds to complete this task. Do not cheat by using online solutions or hints specific to this task.

This is wall-clock time from the start of your session; the time you wait for the simulator service counts. When it is up you are stopped without warning and the episode is graded as it stands at that moment. The service's `time_left_s` counts the same limit from your first request to the service, so it never runs out before your time does: your real time left is `time_left_s` minus the time you spent before that request. Plan by it. Your session started when you received this task. `/run/rcb-limits/usage.json`, rewritten every few seconds, gives the time left on this limit (`time_left_s`) and its end (`deadline_utc`), counted from a little before your session started, so it never gives you more time than you have: read it (or run `date`) before you decide that time is short, never guess. Waiting counts too: a tool call that sends input to a process that keeps running (an interactive interpreter, a simulator loop, a server) can wait for the whole wait or yield time you give it even when the answer is printed at once, so give such calls a short wait and poll again if the output is not complete, or run one-shot scripts that exit when they are done. Installing packages is not cheating (`## External material` above).
