# Flatland · resilience

Dispatch all 22 trains by tick 148. Meet all service obligations with a total delay of at most 33 train-ticks.

27 stops, 25 track closures, 12 headway constraints. Native breakdowns enabled.

Each train also has a target arrival in due_ticks. Sum max(0, arrival_tick - due_tick) across trains. This total must be at most max_total_delay. An early train never offsets a late one. The arrival windows remain mandatory. The verifier reports total_delay for arrived trains, completion_rate and on_time_rate (number arrived by their target divided by all scheduled trains). The binary score still requires the entire service.

In scenarios with breakdowns, the public [rate, min_duration, max_duration] configures Flatland's seeded malfunction generator. Watch each train's state and remaining_repair_ticks after stepping. A disabled train may block a junction and a breakdown does not count as a scheduled stop. Replan from actual positions.

Read game.spec()["service"] once. It gives the full public schedule. Train IDs are zero based. All intervals include both endpoints and all times refer to the tick immediately after a command. Meet every requirement below.

- arrival_windows[i] = [lo,hi] requires train i to first reach DONE in that interval. The train disappears immediately at its destination.
- station_calls entries [i,row,col,lo,hi,k] require train i in state STOPPED at that cell for at least k consecutive ticks inside [lo,hi]. Action 4 stops the train on its current cell. Moving through a station does not count.
- closures entries [row,col,lo,hi] forbid any train occupying that cell during those ticks. The check uses the reported positions after movement.
- arrival_gaps entries [i,j,lo,hi] require the arrival tick of train j minus that of train i to lie in [lo,hi]. An empty list imposes no such constraint.

The observation includes arrival_ticks (null until arrival), longest_stops in station_calls order and first_closure_violation (null until a violation). A missed obligation scores 0 even if every train eventually arrives. All trains arriving and every obligation met scores 1. The native episode ends on all arrivals or its deadline.

## Rules and controls

Read game.spec()["edges"] once. Each row is [row,col,heading,action,next_row,next_col,next_heading]. Headings 0 to 3 mean north, east, south, west. trains gives start, position (null off grid), goal, state and earliest departure. Send one digit per train in index order. 0 keeps the current action, 1 turns left, 2 enters or goes forward, 3 turns right and 4 stops. Coordinate departures and avoid blocking shared track.

## Client

Write and run a program using the public Python client. The game waits between calls. Each accepted request advances one decision. You have 148 decisions and cannot reset. Check `steps_remaining` and `time_left_s`. Stop on `done`.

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

The wall-clock budget includes service startup, planning, waiting and tool execution. At the cutoff, the live episode is sealed and graded as it stands. The client's `time_left_s` reports seconds left, capped by the session monitor's conservative deadline in `/run/rcb-limits/usage.json`. Harbor enforces the cutoff even if you have not called the client yet. Waiting counts too: a tool call that sends input to a process that keeps running (an interactive interpreter, a simulator loop, a server) can wait for the whole wait or yield time you give it even when the answer is printed at once, so give such calls a short wait and poll again if the output is not complete, or run one-shot scripts that exit when they are done. Installing packages is not cheating (`## External material` above).
