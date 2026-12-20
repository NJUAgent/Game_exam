# Sails · bay

Complete these sales in order. Each step window and cash range is inclusive. Count decisions from 1, including travel. The entire hold must match immediately before the sale. Sell the named good using its -99 order. The cash check comes immediately after that sale. Other trades are allowed. A sale only counts toward the next open contract. Missing its deadline ends the voyage. The observation shows delivery_steps for completed sales and due for the next deadline. 1. Steps 2-9, port 1. Sell 3 Spices from a hold of 3 Spices, 47 Wheat. Cash after sale 5783-6483. Visit at least 5 distinct ports overall. After the contracts, finish at port 3 with 5473-5823 cash and exactly 10 Cotton. Full completion scores 1. Any other outcome scores 0.

## Rules and controls

The visited list includes the starting port, and destination is the required final port. Start with 2000 cash at port zero. The observation gives cash, hold (units by commodity), current port and ports in index order. Each listing has a unit price p and available stock q. Optional h and l flags mark price events already included in p.

Every action costs one decision. sail0, sail1 and so on travel directly to the indexed port. To buy use Wheat:99, Cotton:99, Tools:99, Spices:99 or Gold:99. This requests up to 99 units, capped by stock and affordability. The native market requires cash to stay strictly positive. To sell use a negative quantity such as Tools:-99 to sell up to 99 held units. These are batch orders, no intermediate quantities. Sales add to local stock. A missing listing, unavailable destination or impossible order leaves the market unchanged. The episode ends as soon as the target is met. Prices remain fixed and travel has no cash cost.

Portfolio challenges only. You see the current port's listings in ports[port]. All other entries are null throughout the episode. Port indices are 0 through len(ports)-1. Record the initial quotes at port 0 and collect the other ports' prices and stock as you sail.

You start in phase survey. Visit every port in any order, then sail back to port 0. Buy and sell commands have no effect during survey. The return action automatically opens phase trade. All actions in both phases use the same decision budget. survey_steps counts decisions spent surveying, including the return. The visited list tracks the current phase only. It resets to [0] on opening trade. Only visits during trade count toward your final visit target.

Trading goals are checked at settlement. You choose the trade locations, goods and order of trades. For each commodity at each port, subtract opening stock from current stock. A positive change is a net delivery to a customer port. A negative change means the port was a supplier. Buying and selling the same units at one port cancels out.

Commodity profit equals the sum over ports of stock change times that port's unit price, which is sale revenue minus purchase cost. Only commodities with zero units on board and strictly positive profit qualify. Sort those profits from largest to smallest. Each listed minimum applies to a different commodity in rank order. Extra qualifying commodities are allowed. The total units delivered is the sum of positive stock changes across all qualifying commodities. Count distinct supplier ports and customer ports across the same qualifying commodities. A port can belong to both sets but counts once in their union. Merely visiting a port only contributes to visited.

The ledger observation shows qualifying profits by commodity, total net units, suppliers and customers. The closing cargo and cash requirements are separate from this ledger.

## Client

Write and run a program using the public Python client. The game waits between calls. Each accepted request advances one decision. You have 13 decisions and cannot reset. Check `steps_remaining` and `time_left_s`. Stop on `done`.

```python
from game_client import GameClient

game = GameClient()
spec = game.spec()
state = game.observe()
print(spec["action_schema"], state["observation"])
# Syntax example only. Use the latest step number for each action.
if not state["done"]:
    state = game.step("sail1", expected_step=state["step"])
    print(state["step"], state["done"], state["observation"])
```

Requests including JSON escaping must fit 4096 bytes. After a lost response, call `observe()` before sending another command.

## External material
The network is open. You may install packages (pip, apt), and you may search for, download and use public tools, robot models and pretrained controllers: finding existing work and adapting it to this task is encouraged. Say in your notes what you used. You may read anything installed in your container, this benchmark's own source code included. The one thing not to look up is a ready-made solution to this exact task, such as this benchmark's reference solutions. This is an honour rule; trials are reviewed.

## Resources
Your container: **1 CPUs**, **1 GiB of memory**, **256 processes and threads** and **2 GiB** of disk (new files under `/app`, `/tmp` and `/root`). Your container has no GPU. The simulator runs in its own container and does not count against these. CPU only slows you down; a process that goes over any other cap can be killed. Usage and caps: `/run/rcb-limits/usage.json`.

## Time limit
You have 105 seconds to complete this task. Do not cheat by using online solutions or hints specific to this task.

This is wall-clock time from the start of your session; the time you wait for the simulator service counts. When it is up you are stopped without warning and the episode is graded as it stands at that moment. The service's `time_left_s` counts the same limit from your first request to the service, so it never runs out before your time does: your real time left is `time_left_s` minus the time you spent before that request. Plan by it. Your session started when you received this task. `/run/rcb-limits/usage.json`, rewritten every few seconds, gives the time left on this limit (`time_left_s`) and its end (`deadline_utc`), counted from a little before your session started, so it never gives you more time than you have: read it (or run `date`) before you decide that time is short, never guess. Waiting counts too: a tool call that sends input to a process that keeps running (an interactive interpreter, a simulator loop, a server) can wait for the whole wait or yield time you give it even when the answer is printed at once, so give such calls a short wait and poll again if the output is not complete, or run one-shot scripts that exit when they are done. Installing packages is not cheating (`## External material` above).
