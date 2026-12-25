# SpaceChem · Challenge: KOHCTPYKTOP

Inputs — at (2, 10) Arsenic; at (2, 17) Boron; at (3, 3) Silicon Dioxide.

Deliver — at (23, 2) 40 × Silicon Fragment; at (23, 7) 40 × Silicon Fragment (+); at (23, 12) 40 × Silicon Fragment (-). Use at most 5 reactors.

Read /app/manual.md for CE syntax, motion, molecule encoding, pipes and diagnostics. Run `grep -n '^##' /app/manual.md` or `cat /app/manual.md`.

## Rules

- Write a Python generator for one automated production line. Use only the public client. Leave the generator at /app/output/gen.py.
- One timed session, no reset. Each simulation starts a fresh design on this puzzle. Improve after success. All nondominated scores are saved automatically until done or cutoff. No final upload.
- No step cap. Each design costs wall time and is limited to 65536 UTF-8 bytes, 20 seconds and 25 million cycles.

## Scoring

Deliver every target and pass the random-input check where applicable. If no design passes, you score zero. Minimize [cycles, reactors, symbols]. Record Proximity is 100 times the mean of community minimum divided by your minimum per axis across all valid designs. Matching zero earns full credit on that axis. Ties keep the earliest design.

## Client

```python
from spacechem_client import SpaceChem
g = SpaceChem(request_timeout=180)
p = g.spec()["puzzle"]
s = g.observe()
print(p, s["observation"], s["time_left_s"])
# After constructing ce_text, spend time on one run:
# if not s["done"]:
#     s = g.simulate(ce_text)
#     print(s["observation"]["last"])
```

### Observations

Inspect level for molecule graphs, targets for required counts, template for blank CE text, buildings for fixed origins, obstacles for blocked cells and reactor_templates for placeable reactors. Only printed information enters your context.

### Actions and feedback

Connect source outlets to destination inlets with ordered pipe cells on the 32 × 22 map. Program reactor waldos with arrows and commands. They stall at edges. Only unheld molecules wholly in an output zone can leave.
One simulate call sends chunks then runs a design. Check last.status in observation. For invalid or failed inspect error when present and revise. For solved read score and frontier. After a lost response call observe before retrying. Stop if done.

## External material
You may install packages you need (pip, apt), and you may read anything installed in your container, the simulator's and this benchmark's own source code included. Please solve the task yourself: do not search the web for, or download, a ready-made solution to it, such as published or reference solutions, recorded demonstrations, or policies trained for it. This is an honour rule; trials are reviewed. The network reaches your model's API and the package registries (PyPI, Debian / Ubuntu archives) only.

## Resources
Your container: **1 CPUs**, **1 GiB of memory**, **256 processes and threads** and **2 GiB** of disk (new files under `/app`, `/tmp` and `/root`). Your container has no GPU. The simulator runs in its own container and does not count against these. CPU only slows you down; a process that goes over any other cap can be killed. Usage and caps: `/run/rcb-limits/usage.json`.

## Time limit
You have 3600 seconds to complete this task. Do not cheat by using online solutions or hints specific to this task.

This is wall-clock time from the start of your session; the time you wait for the simulator service counts. When it is up you are stopped without warning and the episode is graded as it stands at that moment. The service's `time_left_s` counts the same limit from your first request to the service, so it never runs out before your time does: your real time left is `time_left_s` minus the time you spent before that request. Plan by it. Your session started when you received this task. `/run/rcb-limits/usage.json`, rewritten every few seconds, gives the time left on this limit (`time_left_s`) and its end (`deadline_utc`), counted from a little before your session started, so it never gives you more time than you have: read it (or run `date`) before you decide that time is short, never guess. Waiting counts too: a tool call that sends input to a process that keeps running (an interactive interpreter, a simulator loop, a server) can wait for the whole wait or yield time you give it even when the answer is printed at once, so give such calls a short wait and poll again if the output is not complete, or run one-shot scripts that exit when they are done. Installing packages is not cheating (`## External material` above).
