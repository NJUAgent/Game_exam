# CodinGame · BlockOut

**Task.** Clear layers by packing falling three-dimensional blocks. Keep the well from overflowing through 200 placement turns.

## Rules

- A block falls vertically until it reaches the floor or an occupied voxel. Each completely filled horizontal layer disappears and blocks above it settle downward. The referee supplies the permitted orientations of the incoming block.
- **Control your seat with a program.** Read the text sent to your bot on stdin. Write only game actions to stdout, flush each reply and stop on EOF. Reply deadlines run while your program computes. You can print diagnostics to stderr during practice.
- **Practise before submitting.** Complete at least one public practice run. You may repeat this scenario and revise your bot within the authoring budget. Practice earns no formal credit.
- **Submission.** Save one self-contained Python file at `/app/output/bot.py` before ending your session. The saved version runs in a fresh process for each formal match. You cannot edit it between matches, reset a match or undo an action.

## Scoring

Each formal sequence scores 1 if the native referee reports survival through all placements and 0 otherwise. Average the scores across the scheduled sequences.

## Client (`codingame-practice`)

```bash
command -v codingame-practice           # locate the client without starting a match
# codingame-practice /app/output/bot.py  # run one public match using authoring time
```

Only the running bot receives turn inputs. Practice prints a final JSON object. Read `scores[submission_seat]` for your native result (zero-based seat). `points` is 1 for success and 0 otherwise. A failed command with no result gives no confirmation of practice. Check your diagnostics and run it again. Practice can take up to 60 seconds of referee time.

### Observations

Each placement starts with a line describing the current well. It begins with width, height and depth, followed by the occupancy string. Read the number of available orientations on the next line. Each orientation line gives its ID, width, height, depth and voxel string. The occupancy strings use `#` for a filled voxel and `.` for an empty one. They enumerate x fastest, then y, then z. y is vertical and zero is the bottom.

### Actions and feedback

Print `rotationId x z` for one supplied orientation and an in-bounds horizontal placement. Use `0 <= x <= well_width - block_width` and `0 <= z <= well_depth - block_depth`. The next well reflects the drop and layer clears. Invalid rotation, out-of-bounds placement, overflow or timeout loses the sequence. The first reply has 1,000 ms. Subsequent placements have 150 ms.

## Delivery and formal evaluation

Submit at most 256 KiB of self-contained Python 3 source using the standard library. Each formal process runs without network access and has 128 MiB of memory. Only the public practice scenario is available during development. The development verifier awards 1 for a valid frozen submission after practice and 0 otherwise. Formal points are awarded separately using the matches described above. Save your final file before the deadline.

## External material
You may install packages you need (pip, apt), and you may read anything installed in your container, the simulator's and this benchmark's own source code included. Please solve the task yourself: do not search the web for, or download, a ready-made solution to it, such as published or reference solutions, recorded demonstrations, or policies trained for it. This is an honour rule; trials are reviewed. The network reaches your model's API and the package registries (PyPI, Debian / Ubuntu archives) only.

## Resources
Your container: **2 CPUs**, **1.5 GiB of memory**, **128 processes and threads** and **2 GiB** of disk (new files under `/app`, `/tmp` and `/root`). Your container has no GPU. The simulator runs in its own container and does not count against these. CPU only slows you down; a process that goes over any other cap can be killed. Usage and caps: `/run/rcb-limits/usage.json`.

## Time limit
You have 600 seconds to complete this task. Do not cheat by using online solutions or hints specific to this task.

This is the wall-clock development budget, including reading, editing, compiling and local game tests. At the cutoff, only the final files saved in `/app/output/` are collected and independently evaluated. Use `time_left_s` and `deadline_utc` in `/run/rcb-limits/usage.json` to plan. The game's simulation time and per-turn bot computation limits are separate from this development budget.
