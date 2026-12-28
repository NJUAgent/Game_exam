# Clear at least 10 lines

Play one episode without reset. Clear at least 10 lines. The public action cap is 1000. The native game can end earlier. Reaching the target does not terminate the native engine. You may finish your program once satisfied or continue to improve your score.

Each action executes one native step including native gravity. The RGB contains the padded board, active piece, four-piece preview and one-piece holder. Actions are MOVE_LEFT, MOVE_RIGHT, MOVE_DOWN, ROTATE_CLOCKWISE, ROTATE_COUNTERCLOCKWISE, HARD_DROP, SWAP, NO_OP.

Ranking uses total lines cleared. Native return is separately preserved. A rewarded placement earns 1 + 10 times the square of lines cleared on that placement; native game-over reward is zero. Scores are not normalized. The benchmark averages scores across its fixed tasks using the shared family macro. A native game-over, action cap or session cutoff grades the state reached so far. Target achievement and termination are separate.

## Client

Write and run your control program. Observations return to that program; choose when to view them. There are no automatic model calls between moves.

```python
from game_client import GameClient

game = GameClient()
obs = game.observe()  # Read-only; does not spend an action.
print(game.spec())    # Exact legal action strings.
game.save_image(obs, "/app/output/frame.png")
# After choosing an action from the image:
# obs = game.step(action, expected_step=obs["step"])
```

Use GameClient from game_client. game.observe() reads without advancing; game.spec() returns the exact action enum. Each game.step(action, expected_step=obs["step"]) returns the next observation and advances one native step. The PNG is obs["observation"]["image_png_base64"]. Save it using game.save_image(obs, "/app/output/frame.png") and inspect it with a viewer when needed. Stop sending actions when done is true. All accepted actions, including debugging attempts and illegal board moves, consume the same episode. Invalid action strings are rejected.

## External material
The network is open. You may install packages and use public tools or general game-playing methods. Say in your notes what you used. Do not look up a ready-made solution, seed, map or action sequence for this exact task, including reference solutions. Obtain the game state only through the documented service endpoints.

## Resources
Your container: **1 CPUs**, **1 GiB of memory**, **256 processes and threads** and **2 GiB** of disk (new files under `/app`, `/tmp` and `/root`). Your container has no GPU. The simulator runs in its own container and does not count against these. CPU only slows you down; a process that goes over any other cap can be killed. Usage and caps: `/run/rcb-limits/usage.json`.

## Time limit
You have 600 seconds to complete this task. Do not cheat by using online solutions or hints specific to this task.

The wall-clock budget includes service startup, planning, waiting and tool execution. At the cutoff, the live episode is sealed and graded as it stands. The client's `time_left_s` reports seconds left, capped by the session monitor's conservative deadline in `/run/rcb-limits/usage.json`. Harbor enforces the cutoff even if you have not called the client yet. Waiting counts too: a tool call that sends input to a process that keeps running (an interactive interpreter, a simulator loop, a server) can wait for the whole wait or yield time you give it even when the answer is printed at once, so give such calls a short wait and poll again if the output is not complete, or run one-shot scripts that exit when they are done. Installing packages is not cheating (`## External material` above).
