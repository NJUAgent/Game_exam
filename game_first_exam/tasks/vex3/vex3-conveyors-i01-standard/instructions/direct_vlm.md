# Vex 3 · Act 4

Cross both speed belts in Act 4.

Reach x ≥ 690 and y ≤ 271 on the upper belt for 15 points. Land on the lower belt (x from 695 to 795, y near 470) for 30. Return left along it on the ground to x ≤ 640 at the same height for 55. Coordinates are in world pixels with y increasing downward. “Near” means less than 1 pixel away. Grounded means a standing, running or sliding ground state with zero vertical velocity.

Reach milestones in order. Each pays once. The challenge ends at the last milestone, the native exit, the first death or the 1,500-action limit. Earlier points are kept. Score and accumulated reward equal the points earned divided by 100. Success requires all milestones. The benchmark averages the five scores equally.

The game uses its native 30 Hz physics clock. The simulator waits for local assets to load before advancing the browser clock. After the character lands at spawn, play pauses between actions.

Read the RGB screenshot to time each move. Choose `wait` (no keys), `left`, `right`, `down`, `jump` (up), `jump_left`, `jump_right` or `slide` (right + down). These commands hold the arrow keys for up to 64 ms. Prefix any command with `tap_` for one 16 ms interval, including `tap_wait` to advance without pressing keys. Each submission costs one action. The simulator checks milestones and stopping conditions every 16 ms and releases the keys when the move or episode ends. A single short tap may end before the next physics update. World coordinates and native checkpoint records are private to the verifier.

## How to respond

Each decision provides the current RGB screenshot, legal action strings, your previous action, step, remaining actions and time left. The game waits for your reply while the wall clock runs. Return exactly one of the listed action strings, without quotes, code or commentary. The controller submits it and stops when the episode ends.
