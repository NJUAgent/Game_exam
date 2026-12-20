# LLLOOOT! · shadow

Escape mansion 4 after collecting all loot and mapping every room. Avoid being spotted. Earn 0.25 × loot / total even on an unfinished run. A successful exit adds 0.60 plus 0.15 / (1 + spotted). A clean exit scores 1, an exit after one spotting scores 0.925. Being spotted does not end play.

## Rules and controls

You start outside the building with five health. Explore by moving through rooms and looking through openings. A cell stays mapped once seen. Coins on furniture count, and some guards carry a purse worth one coin. Food restores one health up to five. Health at zero ends the run.

- Use `up`, `down`, `left` or `right` to step one tile. To leap two tiles use `leap_up`, `leap_down`, `leap_left` or `leap_right`. Use `wait` to stay put for one turn. Even a blocked input costs a decision. Compare `turns` to see if guards moved.
- Walk onto a coin or step toward the furniture holding it. A leap collects coins along its path. Leap across a gate or through a window from the adjacent tile. Step through doors. A blocked leap may become a step. You cannot leap from water.
- Guards patrol, investigate light and noise and chase intruders. Darkness reduces detection range. Hide under furniture, in bushes or underwater while you have air. Step toward a torch to toggle it. Leaping over a lit torch douses it. Creaky boards make noise when you land on them.
- To pick a pocket, step toward the same guard on two consecutive turns while staying adjacent and out of pursuit. Leaping toward an adjacent guard who is not chasing you can knock them out and collect their purse or key. A pursuing guard can damage you at close range. The `spotted` counter increases when a guard enters a chase. An alert alone leaves it unchanged. Knockouts are allowed.
- For an escape, collect all coins including purses and reach 100% mapped. When `ready` becomes true, move to any map edge and step outward. A vault key can unlock closed rooms.

## Observations and feedback

Read `map[y][x]` with your position in `x`, `y`. Coordinates start at zero in the top left and increase right and down. Actors and coins are listed separately. `light` uses the same indexing with 1 for lit tiles and 0 for darkness or unknown tiles.

| Map | Meaning |
|---|---|
| `?` | Unseen |
| `.` `,` `!` `~` | Floor, grass, known creaky board, water |
| `#` `O` `T` | Wall, blocking furniture, torch |
| `H` | Hiding place you can enter |
| `+` `X` | Door, door requiring the vault key |
| `=` | Gate to leap over |
| `^` `v` `<` `>` | One-way window with allowed leap direction |

`items` lists [x, y, kind] on mapped tiles. Look for `Coin` and `Health`. Multiple items can share a tile. `guards` lists [x, y, facing dx, facing dy, state, has purse, has torch, has key] for visible guards, speakers and nearby silhouettes. States are Relaxed, Angry, Alerted, Chasing and Unconscious.

`mapped` is the whole percentage explored, excluding the pre-mapped exterior. `loot` counts coins collected. `total` is the available coin count. Other fields include `level`, `hp`, `air`, `noisy`, `hidden`, `key`, `knockouts` and `escaped`. Reward is the change in `score`. Status is PLAY, ESCAPED or LOSS. Only a clean exit gives full credit.

## Client

Write and run a program using the public Python client. The game waits between calls. Each accepted request advances one decision. You have 155 decisions and cannot reset. Check `steps_remaining` and `time_left_s`. Stop on `done`.

```python
from game_client import GameClient

game = GameClient()
spec = game.spec()
state = game.observe()
print(spec["action_schema"], state["observation"])
# Syntax example only. Use the latest step number for each action.
if not state["done"]:
    state = game.step("wait", expected_step=state["step"])
    print(state["step"], state["done"], state["observation"])
```

Requests including JSON escaping must fit 4096 bytes. After a lost response, call `observe()` before sending another command.

## External material
The network is open. You may install packages (pip, apt), and you may search for, download and use public tools, robot models and pretrained controllers: finding existing work and adapting it to this task is encouraged. Say in your notes what you used. You may read anything installed in your container, this benchmark's own source code included. The one thing not to look up is a ready-made solution to this exact task, such as this benchmark's reference solutions. This is an honour rule; trials are reviewed.

## Resources
Your container: **1 CPUs**, **1 GiB of memory**, **256 processes and threads** and **2 GiB** of disk (new files under `/app`, `/tmp` and `/root`). Your container has no GPU. The simulator runs in its own container and does not count against these. CPU only slows you down; a process that goes over any other cap can be killed. Usage and caps: `/run/rcb-limits/usage.json`.

## Time limit
You have 160 seconds to complete this task. Do not cheat by using online solutions or hints specific to this task.

This is wall-clock time from the start of your session; the time you wait for the simulator service counts. When it is up you are stopped without warning and the episode is graded as it stands at that moment. The service's `time_left_s` counts the same limit from your first request to the service, so it never runs out before your time does: your real time left is `time_left_s` minus the time you spent before that request. Plan by it. Your session started when you received this task. `/run/rcb-limits/usage.json`, rewritten every few seconds, gives the time left on this limit (`time_left_s`) and its end (`deadline_utc`), counted from a little before your session started, so it never gives you more time than you have: read it (or run `date`) before you decide that time is short, never guess. Waiting counts too: a tool call that sends input to a process that keeps running (an interactive interpreter, a simulator loop, a server) can wait for the whole wait or yield time you give it even when the answer is printed at once, so give such calls a short wait and poll again if the output is not complete, or run one-shot scripts that exit when they are done. Installing packages is not cheating (`## External material` above).
