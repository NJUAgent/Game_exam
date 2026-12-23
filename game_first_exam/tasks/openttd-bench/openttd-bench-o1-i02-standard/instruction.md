# Operate a railway

Control your railway company for two game years. Deliver 3,000 passengers across your network for full credit. Your score is `min(100, 100 * passengers / 3000)`. Only passengers accepted at their destination count. All towns count, regardless of profit.

## Rules

You start with $2,000,000 and no loan. Use only your own company's authenticated commands. Rail is the only allowed transport mode. There is no reset or command count limit. Only the final game state is scored. No submission file is required.

## Client

Use `ottd docs`, `ottd state` and `ottd docs rail.station` to inspect the API, company and construction commands. You can automate actions in Python.

```python
from openttd_client import Game
g = Game()
print(g.inspect.towns(limit=50)["towns"])  # Town coordinates and populations
print(g.rail.engines())                     # Available rail engines
```

Construction and inspection leave the game clock paused. Use `g.wait(months=3)` to advance three months. Check the game date, deliveries, accounts, vehicles and events as you go. After you finish or reach the time limit, the server automatically advances to the end of the scenario.

## External material
The network is open. You may install packages, read installed code and use public tools and documentation. Say in your notes what you used. Do not look up ready-made solutions or hints for this exact task, including reference solutions. Trials are reviewed.

## Resources
Your container: **2 CPUs**, **2 GiB of memory**, **256 processes and threads** and **2 GiB** of disk (new files under `/app`, `/tmp` and `/root`). Your container has no GPU. The simulator runs in its own container and does not count against these. CPU only slows you down; a process that goes over any other cap can be killed. Usage and caps: `/run/rcb-limits/usage.json`.

## Time limit
You have 1200 seconds to complete this task. Do not cheat by using online solutions or hints specific to this task.

Harbor times your company control session, including thinking, tools and waits. Installation and automatic settlement are separate. Run `ottd-time` in a Codex or Claude tool shell for an estimate since the agent process started. Allow for launch overhead. A null estimate means the clock is unavailable. The resource monitor starts during environment setup. Ignore its time_left_s and deadline_utc for this task.
