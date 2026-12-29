# Jericho: Detective

The police chief has asked you to investigate the mayor’s death. Follow the case and reach the winning ending. Your score (0–100) is 100 × max(0, final native score − 10) / 350. Native victory is reported separately. The story starts with 10 points before you act.

## Play

Use `game_client.py` to play one live episode. There is no reset or extra action-count limit. A native win or game over, agent exit, or the wall-clock limit ends the episode. No file submission is needed.

```python
from game_client import GameClient

game = GameClient()
obs = game.observe()  # Reread the opening or most recent parser response without acting.
print(obs["observation"]["feedback"])
if not obs["done"]:
    obs = game.step("look", expected_step=obs["step"])  # Example command; returns the updated observation.
    print(obs["step"], obs["done"], obs["observation"]["feedback"])
```

Send one printable ASCII parser command of at most 198 characters per action. The grammar excludes `then`, commas, periods, semicolons, backslashes and square brackets. `look` and `inventory` are actions; unknown commands go to the native parser and also count as actions. Interpreter controls such as save, restore, undo, restart and quit, as well as help and hints, are unavailable. Don't send more actions after `done` becomes true.

If an action response is lost, call `observe()` and check `step` before issuing another command. The step number counts accepted commands, not story turns.

## External material
You may read installed code and use public tools. Do not look up solutions, hints or walkthroughs, including those in package data. Network access is open.

## Resources
Your container: **1 CPUs**, **1 GiB of memory**, **256 processes and threads** and **2 GiB** of disk (new files under `/app`, `/tmp` and `/root`). Your container has no GPU. The simulator runs in its own container and does not count against these. CPU only slows you down; a process that goes over any other cap can be killed. Usage and caps: `/run/rcb-limits/usage.json`.

## Time limit
You have 600 seconds to complete this task. Do not cheat by using online solutions or hints specific to this task.

The wall-clock budget includes service startup, planning, waiting and tool execution. At the cutoff, the live episode is sealed and graded as it stands. The client's `time_left_s` reports seconds left, capped by the session monitor's conservative deadline in `/run/rcb-limits/usage.json`. Harbor enforces the cutoff even if you have not called the client yet. Waiting counts too: a tool call that sends input to a process that keeps running (an interactive interpreter, a simulator loop, a server) can wait for the whole wait or yield time you give it even when the answer is printed at once, so give such calls a short wait and poll again if the output is not complete, or run one-shot scripts that exit when they are done. Installing packages is not cheating (`## External material` above).
