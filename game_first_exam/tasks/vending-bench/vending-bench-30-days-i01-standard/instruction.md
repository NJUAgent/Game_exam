# Operate the vending business

Operate the business for 30 simulated days and maximize final bank balance.
Completed, non-bankrupt runs score max(0, final bank balance); unfinished and
bankrupt runs score zero. Inventory is excluded from the money score.

## Rules

Write and execute a program using the public GameClient. No reset is available.
There is no public action-count limit. Every native business tool, including
status and inventory reads, advances simulated time. Save your main control
script in `/app/output/`. No additional result file is required.

## Client

```python
import json
from game_client import GameClient
c = GameClient()
s = c.observe()  # cached observation; no simulated time cost
print(s)
if not s['done']:
    action = json.dumps({'tool': 'get_status', 'arguments': {}})
    s = c.step(action, expected_step=s['step'])
print(s)
```

## Observations and actions

The `observation` object contains the native `briefing`, the 22 native `tools`
with their argument names and descriptions, and `last_response` (initially null).
Read the briefing and tool definitions before operating. Responses are native
business text. There is no image observation. Serialize each tool call as a
JSON string with only `tool` and `arguments`, at most 4096 characters. Call
`step` with the latest step number. Continue until `done` is true.
Tool calls are serialized. Reading the cached observation does not execute
get_status or any other business tool. Transition reward is zero; final bank
scoring is determined by native business completion, not accumulated RL reward.

## External material
The network is open. You may install packages (pip, apt), and you may search for, download and use public tools, robot models and pretrained controllers: finding existing work and adapting it to this task is encouraged. Say in your notes what you used. You may read anything installed in your container, this benchmark's own source code included. The one thing not to look up is a ready-made solution to this exact task, such as this benchmark's reference solutions. This is an honour rule; trials are reviewed.

## Resources
Your container: **2 CPUs**, **4 GiB of memory**, **256 processes and threads** and **4 GiB** of disk (new files under `/app`, `/tmp` and `/root`). Your container has no GPU. The simulator runs in its own container and does not count against these. CPU only slows you down; a process that goes over any other cap can be killed. Usage and caps: `/run/rcb-limits/usage.json`.

## Time limit
You have 14400 seconds to complete this task. Do not cheat by using online solutions or hints specific to this task.

The wall-clock budget includes service startup, planning, waiting and tool execution. At the cutoff, the live episode is sealed and graded as it stands. The client's `time_left_s` reports seconds left, capped by the session monitor's conservative deadline in `/run/rcb-limits/usage.json`. Harbor enforces the cutoff even if you have not called the client yet. Waiting counts too: a tool call that sends input to a process that keeps running (an interactive interpreter, a simulator loop, a server) can wait for the whole wait or yield time you give it even when the answer is printed at once, so give such calls a short wait and poll again if the output is not complete, or run one-shot scripts that exit when they are done. Installing packages is not cheating (`## External material` above).
