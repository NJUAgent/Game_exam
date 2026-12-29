# Frozen task review

This PR includes three native Tetris tasks, following main a95d802. The registry label, schema and contract use the common client_exam host contract.

## Interaction

Only coding is declared. The public observation is a native PNG, and each string action advances one native step. The available direct VLM route requires another observation profile. There is no browser or live desktop. Observe does not advance the game. The 600-second session budget includes planning and tools. The action cap is 1000 for each task.

## Scoring and termination

The target is at least 1, 4 or 10 lines depending on the Task. Ranking uses total lines cleared. Native return and the derived line-clear component are retained separately. Scores are not normalized. The family macro averages across the fixed Tasks. A valid failure can have a nonzero native score. Missing or invalid runs are handled by the common reports and cannot count as completed coverage.

The engine keeps its native termination. Reaching the task target does not stop it. A program may finish early, and the common collector grades the current state. The shared action and session caps add evaluation cutoffs without altering native transition dynamics.

## Native fidelity

The [pinned upstream engine source](https://github.com/Max-We/Tetris-Gymnasium/blob/b09ac36b55a532f030a3b71f90e2c94fb14f26b5/tetris_gymnasium/envs/tetris.py) was inspected directly for reset, step, native reward/termination and rendering; these remain delegated to the original package. `SOURCE.json` records the matching commit and distribution hash.

Task seeds and reference actions are compared with a separately created native environment. The checks cover initial state and RGB, each reference action, rewards, state changes and a continuation to native game-over. Existing tests cover the native action mapping, seeded trajectories, illegal actions, and grade consistency. There is no custom physics or replacement renderer.

## Isolation and evidence

Agent and simulator run separately. Source tasks follow upstream network staging. Acceptance uses the restricted policy, a sealed resource monitor and a separate no-network verifier. Main and sim use one CPU and one GiB; process caps are 256 and 128, and main storage has a two-GiB budget. The additional resource enforcement switch remains upstream default `RCB_LIMITS_ENFORCE=0`; CPU/memory/PID Docker limits still apply. Resource-exhaustion behavior with enforcement enabled was not exercised. No model evaluation is included.

## Acceptance result

See [Task acceptance](tetris-task-acceptance.md) for the actual commands, results, four-record evidence checks, and remaining validation boundaries.
