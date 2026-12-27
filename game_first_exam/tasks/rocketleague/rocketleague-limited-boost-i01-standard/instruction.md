# Rocket League 2D · Continuous match

Play one continuous match against the native opponent for up to 132 actions.

Drive the left car into the ball to score at the right goal. Defend the left goal. The match uses seed 42 throughout. Play continues on the same page after every goal. The native game handles the goal animation and restarts play with the current score. Actions during that animation count against the budget.

Each action holds one key combination for 160 ms of game time. Play pauses between actions. Choose `wait`, `left`, `right`, `brake`, `jump`, `jump_left`, `jump_right`, `boost_left`, `boost_right`, `jump_boost_left` or `jump_boost_right`. These map to A/D for direction, S for braking, W for jumping and Space for boost. Space is always passed to the game. The exam places no limit on boost requests. The task ID `limited-boost` is retained for compatibility.

Read the RGB screenshot and the native scoreboard fields `goals_for` and `goals_against` in the observation. The game pauses between actions.

At the action limit, your score is goals for / max(1, goals for + goals against). A 2–1 win earns 2/3, a 1–2 loss earns 1/3 and a 1–1 draw earns 1/2. A scoreless match earns 0. The simulator records +1 for each goal for and −1 for each goal against. Success requires finishing ahead. A submission that ends before the action limit earns 0 even if you are leading. The four tasks have equal weight.

Write and run a Python controller in the agent workspace. Use the live service through `/app/game_client.py`.

```python
from game_client import GameClient
game = GameClient()
print(game.spec())
obs = game.observe()
game.save_image(obs, "frame.png")
# obs = game.step(action, expected_step=obs["step"])
```

Read `step`, `done`, `steps_remaining` and `time_left_s` from the reply and the PNG from `obs["observation"]["image_png_base64"]`. Stop when `done` is true. The client submits one action with the current step and generates a request ID unless supplied. To retry a lost reply, reuse the same ID and payload. No reset is available. The verifier reads simulator records, not agent files.

## External material
The network is open. You may install packages (pip, apt), and you may search for, download and use public tools, robot models and pretrained controllers: finding existing work and adapting it to this task is encouraged. Say in your notes what you used. You may read anything installed in your container, this benchmark's own source code included. The one thing not to look up is a ready-made solution to this exact task, such as this benchmark's reference solutions. This is an honour rule; trials are reviewed.

## Resources
Your container: **1 CPUs**, **1 GiB of memory**, **256 processes and threads** and **2 GiB** of disk (new files under `/app`, `/tmp` and `/root`). Your container has no GPU. The simulator runs in its own container and does not count against these. CPU only slows you down; a process that goes over any other cap can be killed. Usage and caps: `/run/rcb-limits/usage.json`.

## Time limit
You have 600 seconds to complete this task. Do not cheat by using online solutions or hints specific to this task.

The wall-clock budget includes service startup, planning, waiting and tool execution. At the cutoff, the live episode is sealed and graded as it stands. The client's `time_left_s` reports seconds left, capped by the session monitor's conservative deadline in `/run/rcb-limits/usage.json`. Harbor enforces the cutoff even if you have not called the client yet. Waiting counts too: a tool call that sends input to a process that keeps running (an interactive interpreter, a simulator loop, a server) can wait for the whole wait or yield time you give it even when the answer is printed at once, so give such calls a short wait and poll again if the output is not complete, or run one-shot scripts that exit when they are done. Installing packages is not cheating (`## External material` above).
