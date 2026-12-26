# CodinGame · Selenia City

You build transport for a lunar city. New buildings and resources arrive each month. Astronauts need to reach buildings of their own destination type.

**Task.** Use the budget to deliver astronauts quickly and distribute them among compatible destinations.

## Rules

- **One decision per month.** Tubes and teleporters are permanent. Pods carry passengers along tubes. See the transport reference for boarding and month-end resets. Each month has up to 20 simulated days.
{{condition}}

## Scoring

The referee awards points for delivered astronauts. Each delivery earns `50 - days spent + max(0, 50 - prior arrivals at this building this month)`. Instant travel can score on day zero. Undelivered astronauts give no points. For a completed formal map, the score is `min(points / reference points, 1)`. Each map has a fixed reference score. A native failure or a reply timeout earns 0 for that map. The exam averages the scheduled map scores.

{{client}}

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
