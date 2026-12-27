# MiniHack · Room 5×5 · Privileged

Move the NetHack character (`@`) onto the down staircase (`>`) in a lit 5×5 room. There are no monsters or traps. Moving onto `>` wins; no separate descend action is needed.

**Work with a program.** The native environment runs in your container. You may inspect the installed benchmark code and the full local state through `session.env`, reset freely and try alternative plans. Nothing is put into your context automatically. Print or save whichever observations your code needs. Keep your main script at `/app/output/gen.py`.

**Submit `/app/output/actions.json`.** Save the actions from your chosen episode with `session.save()`. The evaluator runs that sequence from the frozen initial state in a fresh, separate environment. Your local state, claimed score and final chat message do not determine the score. A successful replay earns **100 points**; an unsuccessful, missing or invalid submission earns **0**.

## Python interface

Run your script with `/app/minihack_python /app/output/gen.py`. This launcher prepares the native MiniHack process.

```python
from privileged import Session

session = Session()                       # creates one native environment at the starting state
obs = session.observe()                    # {'step': 0, 'done': False, 'observation': {...}}
print(session.spec()['action_schema']['enum'])  # N, E, S, W, NE, SE, SW, NW
for row in obs['observation']['chars']:     # native 21×79 terminal canvas
    print(''.join(map(chr, row)))
print(obs['observation']['blstats'][:2])    # absolute [column, row] of the character

# Choose your own directions. For example, obs = session.step('E') records one move.
# obs = session.reset() rebuilds the same room and clears the current action list.
print(session.status())                   # success, sim_steps, resets, state_sha
plan = list(session.actions)              # copy the moves you want to check
result = session.replay(plan)             # reset, play the list from the start, return status()
if result['success']:
    session.save()                        # write the current episode to /app/output/actions.json
session.close()                           # releases the native environment
```

The 21×79 array is the NetHack display canvas containing the 5×5 room, not a 21×79 traversable room. Native visibility and memory still determine the displayed cells. `observation` contains the complete native arrays, including the 9×9 character-centered crops, `blstats` and `message`.

Use `session.step(direction)` to record a move and get the updated snapshot. Direct calls to `session.env.step()` bypass the session's history and status tracking. Use `session.reset()` before recording again.

`status()` reports native success, the current episode's recorded action count (`sim_steps`), the number of resets including initialization and replays (`resets`), and a state fingerprint (`state_sha`). `replay(actions)` takes a list of direction strings and makes that replay the current episode. Invalid directions, overlong lists and moves after the episode ends raise `ValueError`. Only `save()` writes the submission. Resetting or replaying leaves a previously saved file intact.

Each direction counts as one native action, even if blocked. At most 100 actions may be submitted. The 100th action exhausts the native limit and earns 0 points even if it reaches the staircase. Reach it by action 99 to score 100. Stop when `done` becomes true. All experiments, resets and replays share one wall-clock limit.

## External material
Network access is open. You may install packages and use public tools and pretrained controllers. Note any external resources used. Do not obtain private verifier data, reference trajectories or a ready-made solution to this task.

## Resources
Your container: **1 CPUs**, **1 GiB of memory**, **256 processes and threads** and **2 GiB** of disk (new files under `/app`, `/tmp` and `/root`). Your container has no GPU. CPU only slows you down; a process that goes over any other cap can be killed. Usage and caps: `/run/rcb-limits/usage.json`.

## Time limit
You have 600 seconds to complete this task. Do not cheat by using online solutions or hints specific to this task.

This is wall-clock time from the start of your session; the time a simulator takes to start counts. When it is up you are stopped without warning and only what is in `/app/output/` at that moment is graded, so save a deliverable as soon as you have one and overwrite it whenever you have a better one. Your session started when you received this task. `/run/rcb-limits/usage.json`, rewritten every few seconds, gives the time left on this limit (`time_left_s`) and its end (`deadline_utc`), counted from a little before your session started, so it never gives you more time than you have: read it (or run `date`) before you decide that time is short, never guess. Waiting counts too: a tool call that sends input to a process that keeps running (an interactive interpreter, a simulator loop, a server) can wait for the whole wait or yield time you give it even when the answer is printed at once, so give such calls a short wait and poll again if the output is not complete, or run one-shot scripts that exit when they are done. Installing packages is not cheating (`## External material` above).
