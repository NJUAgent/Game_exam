# Flatland

Flatland-RL 4.3.0. A central dispatcher gets the full directed rail graph, departure times and poses. The oracle uses breadth-first routing for the first two schedules. A deadlock or unfinished schedule scores zero even with partial arrivals.

## Additional scenarios

- **junction** — Deliver every one of the 14 trains by tick 120 of the native schedule. The action string has 14 digits.
- **rushhour** — Deliver every one of the 22 trains by tick 103 of the native schedule. The action string has 22 digits.
- **terminal** — Deliver every one of the 32 trains by tick 149 of the native schedule. The action string has 32 digits.

## Timetabled services

The remaining fifteen scenarios use native trains with public service obligations. Read game.spec()["service"] once. It gives the full public schedule. Train IDs are zero based. All intervals include both endpoints and all times refer to the tick immediately after a command. Meet every requirement below.

- arrival_windows[i] = [lo,hi] requires train i to first reach DONE in that interval. The train disappears immediately at its destination.
- station_calls entries [i,row,col,lo,hi,k] require train i in state STOPPED at that cell for at least k consecutive ticks inside [lo,hi]. Action 4 stops the train on its current cell. Moving through a station does not count.
- closures entries [row,col,lo,hi] forbid any train occupying that cell during those ticks. The check uses the reported positions after movement.
- arrival_gaps entries [i,j,lo,hi] require the arrival tick of train j minus that of train i to lie in [lo,hi]. An empty list imposes no such constraint.

The observation includes arrival_ticks (null until arrival), longest_stops in station_calls order and first_closure_violation (null until a violation). A missed obligation scores 0 even if every train eventually arrives. All trains arriving and every obligation met scores 1. The native episode ends on all arrivals or its deadline.

## Coordinated schedules

- **platform-order** — Coordinate shared platforms at (21, 6), (7, 11) and (15, 2). Their 10, 7 and 10 scheduled calls have fixed time slots. Preserve the required arrival spacing while multiple trains use the same platform.
- **counterflow** — Plan opposing movements between (7, 9) and (11, 11). Five trains have scheduled stops at those two ends in one order and eight in reverse order. The seven-cell link has intermittent closures. Use the published graph to avoid blocking an approaching train.
- **arrival-pulse** — Maintain a chain of 23 exact arrival gaps across all 24 trains. Eight groups include simultaneous arrivals. Trains with the same arrival time must finish on the same tick, while intermediate stops and closures still apply.

## Delay and disruption

Six services add a global lateness budget. Recovery isolates breakdowns. Possession adds closed tracks. Headway links arrival times. Cascade combines stop requirements and closures with breakdowns. Peak runs 36 trains. Resilience combines all four types of constraint with live faults. Each instance has its own confirmed route under the published seed.

Each train also has a target arrival in due_ticks. Sum max(0, arrival_tick - due_tick) across trains. This total must be at most max_total_delay. An early train never offsets a late one. The arrival windows remain mandatory. The verifier reports total_delay for arrived trains, completion_rate and on_time_rate (number arrived by their target divided by all scheduled trains). The binary score still requires the entire service.

In scenarios with breakdowns, the public [rate, min_duration, max_duration] configures Flatland's seeded malfunction generator. Watch each train's state and remaining_repair_ticks after stepping. A disabled train may block a junction and a breakdown does not count as a scheduled stop. Replan from actual positions.

## Interface

Read game.spec()["edges"] once. Each row is [row,col,heading,action,next_row,next_col,next_heading]. Headings 0 to 3 mean north, east, south, west. trains gives start, position (null off grid), goal, state and earliest departure. Send one digit per train in index order. 0 keeps the current action, 1 turns left, 2 enters or goes forward, 3 turns right and 4 stops. Coordinate departures and avoid blocking shared track.

The standard agent writes code against GameClient. Only structured observations are public. The game advances on requests and has no reset. The video is spectator evidence.

## Evaluation

Deliver every train to its destination before the native episode ends. The verifier checks the simulator result and reports a binary win. [Scenarios and replays](../../tasks/flatland/README.md) cover all fixed openings. Reference runs check reproducibility. They do not estimate generalization or model strength.

From the repository root, run `harbor run --game-suite flatland --standard --list` for discovery. Run `bash game_first_exam/tests/benchmarks/flatland/verify_harbor.command` for all oracles and a losing control. No model key is needed.

Simulator dependencies use the Tsinghua PyPI mirror with a 90-second read timeout. The native test image defaults to PyPI and accepts --build-arg PIP_INDEX_URL for other networks.
