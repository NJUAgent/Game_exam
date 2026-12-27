# CodinGame · Selenia City

You build transport for a lunar city. New buildings and resources arrive each month. Astronauts need to reach buildings of their own destination type.

**Task.** Use the budget to deliver astronauts quickly and distribute them among compatible destinations.

Read the offline **Selenia City · Transport reference** with `cat /app/manual.md` during authoring. This starts no match.

## Rules

- **One decision per month.** Tubes and teleporters are permanent. Pods carry passengers along tubes. See the transport reference for boarding and month-end resets. Each month has up to 20 simulated days.
- **Control your seat with a program.** Read the text sent to your bot on stdin. Write only game actions to stdout, flush each reply and stop on EOF. Reply deadlines run while your program computes. You can print diagnostics to stderr during practice.
- **Practise before submitting.** Complete at least one public practice run. You may repeat this scenario and revise your bot within the authoring budget. Practice earns no formal credit.
- **Submission.** Save one self-contained Python file at `/app/output/bot.py` before ending your session. The saved version runs in a fresh process for each formal match. You cannot edit it between matches, reset a match or undo an action.

## Scoring

The referee awards points for delivered astronauts. Each delivery earns `50 - days spent + max(0, 50 - prior arrivals at this building this month)`. Instant travel can score on day zero. Undelivered astronauts give no points. For a completed formal map, the score is `min(points / reference points, 1)`. Each map has a fixed reference score. A native failure or a reply timeout earns 0 for that map. The exam averages the scheduled map scores.

## Client (`codingame-practice`)

```bash
command -v codingame-practice           # locate the client without starting a match
# codingame-practice /app/output/bot.py  # run one public match using authoring time
```

Only the running bot receives turn inputs. Practice prints a final JSON object. Read `scores[submission_seat]` for your native result (zero-based seat). `points` gives the raw transport score. A failed command with no result gives no confirmation of practice. Check your diagnostics and run it again. Practice can take up to 60 seconds of referee time.

### Observations

Each decision starts with one line containing available resources. Unspent resources earn 10% interest rounded down before the next month's grant. Read the following three counted sections. Each section has its row count on a separate line.

| Section | Row fields |
|---|---|
| Existing routes | `building_a building_b capacity`. A capacity of zero denotes a one-way teleporter from A to B. |
| Existing pods | `pod_id stop_count stop_id...` |
| New buildings | `type id x y`. Type 0 then has `astronaut_count destination_type...`. Every other type is a destination building. |

Building IDs remain valid across months. Maintain your own record of buildings previously announced.

### Actions and feedback

| Command | Effect |
|---|---|
| `TUBE a b` | Build a two-way tube. Cost is the floor of ten times its Euclidean length. |
| `UPGRADE a b` | Add one daily slot for `base cost × new capacity`. |
| `TELEPORT a b` | Build a one-way link for 5,000 resources. Each building can have only one teleporter endpoint. |
| `POD id stop1 stop2 ...` | Create a pod on a route of connected stops for 1,000 resources. IDs are integers from 0 to 500. |
| `DESTROY id` | Remove a pod and recover 750 resources. |
| `WAIT` | Place no commands. |

Separate commands with semicolons. A building can have up to five attached tubes. Tube interiors cannot cross existing tubes or pass through buildings. An infeasible action may be skipped. Check next month's routes, pods and resources for partial execution. Malformed commands can end the game. `print("WAIT", flush=True)` illustrates the output syntax. The first month has 1,000 ms and later months have 500 ms for the response.

## Delivery and formal evaluation

Submit at most 256 KiB of self-contained Python 3 source using the standard library. Each formal process runs without network access and has 128 MiB of memory. Only the public practice scenario is available during development. The development verifier awards 1 for a valid frozen submission after practice and 0 otherwise. Formal points are awarded separately using the matches described above. Save your final file before the deadline.

## External material
You may install packages you need (pip, apt), and you may read anything installed in your container, the simulator's and this benchmark's own source code included. Please solve the task yourself: do not search the web for, or download, a ready-made solution to it, such as published or reference solutions, recorded demonstrations, or policies trained for it. This is an honour rule; trials are reviewed. The network reaches your model's API and the package registries (PyPI, Debian / Ubuntu archives) only.

## Resources
Your container: **2 CPUs**, **1.5 GiB of memory**, **128 processes and threads** and **2 GiB** of disk (new files under `/app`, `/tmp` and `/root`). Your container has no GPU. The simulator runs in its own container and does not count against these. CPU only slows you down; a process that goes over any other cap can be killed. Usage and caps: `/run/rcb-limits/usage.json`.

## Time limit
You have 600 seconds to complete this task. Do not cheat by using online solutions or hints specific to this task.

This is the wall-clock development budget, including reading, editing, compiling and local game tests. At the cutoff, only the final files saved in `/app/output/` are collected and independently evaluated. Use `time_left_s` and `deadline_utc` in `/run/rcb-limits/usage.json` to plan. The game's simulation time and per-turn bot computation limits are separate from this development budget.
