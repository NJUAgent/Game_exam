# Opus Magnum / Weave

Build one machine that delivers at least 6 copies of each required product in a single omsim run.

Use three homogeneous chains of three atoms each (Water, Fire and Earth). Produce a straight Water–Fire–Earth chain and two chains with 120-degree bends at their centers, Fire–Earth–Water and Earth–Water–Fire. All bonds are single. Chains are straight unless specified.

## Rules

- Use one input port for each reagent ID (0–2) and one standard output port for each product ID (0–2). Use `out-std` for every output. The omsim metrics `overlap`, `duplicate reagents` and `duplicate products` must all be zero.
- Submit up to 12 candidates in one episode without resets. Each submission starts a fresh simulation and has a 60-second limit including layout checks. Invalid layouts consume a submission.
- The first valid solution ends the episode with 100 points. An unsolved episode earns 0. Cost, cycles, area and instruction count do not affect the score.

## Client

Use the Python client in `/app/game_client.py` to read the puzzle and submit your machine.

```python
import base64
from game_client import GameClient

game = GameClient(startup_timeout=120, request_timeout=75)
obs = game.observe()  # Reading the current state costs no submissions.
puzzle = base64.b64decode(obs["observation"]["puzzle_base64"])
# Once you have the binary solution_bytes, submit with the current step number.
# action = base64.b64encode(solution_bytes).decode("ascii")
# obs = game.step(action, expected_step=obs["step"])
# print(obs["observation"]["last_result"], obs["done"], obs["steps_remaining"])
```

Inspect `last_result` for the verdict and any simulation error. Stop when `done` is true. If the response is lost or the step number is stale, call `observe()` to check progress before submitting again.

## Local testing

The public `omsim` CLI (commit `7f2f447`), GCC, C headers and Make are installed.
Save the decoded puzzle from the client and your candidate to local files. For example, run
`omsim --puzzle-file input.puzzle -- candidate.solution` to test production locally.
Also check the port and overlap rules above. Local tests use time but no submissions.
Only solutions submitted through the client before cutoff can earn credit. If generation
hits its output limit, the last sealed game state determines the score.

## File formats

The puzzle is a binary `.puzzle` file (version 3). Submit standard Base64 of a binary `.solution` file (version 7, at most 3,072 bytes before encoding).

For the solution header use little-endian uint32 version, length-prefixed puzzle ID and solution name, uint32 zero for an unsolved score table, and uint32 part count. Strings have a variable-length 7-bit byte count followed by UTF-8. Each part starts with its string type, byte 1, then int32 x, y, size, rotation, IO index and instruction count. Each instruction has an int32 tape position and a one-byte opcode. Include track coordinates for tracks, an arm number for every part and conduit information for conduits. Puzzle ID for this task is `Weave`.

## External material
The network is open. You may install packages and use public tools or general game-playing methods. Say in your notes what you used. Do not look up a ready-made solution, seed, map or action sequence for this exact task, including reference solutions. Obtain the game state only through the documented service endpoints.

## Resources
Your container: **2 CPUs**, **2 GiB of memory**, **256 processes and threads** and **2 GiB** of disk (new files under `/app`, `/tmp` and `/root`). Your container has no GPU. The simulator runs in its own container and does not count against these. CPU only slows you down; a process that goes over any other cap can be killed. Usage and caps: `/run/rcb-limits/usage.json`.

## Time limit
You have 1800 seconds to complete this task. Do not cheat by using online solutions or hints specific to this task.

This is wall-clock time from the start of your session; the time you wait for the simulator service counts. When it is up you are stopped without warning and the episode is graded as it stands at that moment. The service's `time_left_s` counts the same limit from your first request to the service, so it never runs out before your time does: your real time left is `time_left_s` minus the time you spent before that request. Plan by it. Your session started when you received this task. `/run/rcb-limits/usage.json`, rewritten every few seconds, gives the time left on this limit (`time_left_s`) and its end (`deadline_utc`), counted from a little before your session started, so it never gives you more time than you have: read it (or run `date`) before you decide that time is short, never guess. Waiting counts too: a tool call that sends input to a process that keeps running (an interactive interpreter, a simulator loop, a server) can wait for the whole wait or yield time you give it even when the answer is printed at once, so give such calls a short wait and poll again if the output is not complete, or run one-shot scripts that exit when they are done. Installing packages is not cheating (`## External material` above).
