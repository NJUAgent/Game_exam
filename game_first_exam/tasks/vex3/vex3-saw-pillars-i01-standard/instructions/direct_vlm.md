# Vex 3 · Act 5

Ascend the three pillars beyond the spawn in Act 5.

Make three grounded landings on successive pillars. Land at x from 864 to 964 near y = 240 for 20 points. Land at x from 1064 to 1164 near y = 190 for 30. Land at x from 1264 to 1364 near y = 140 with flag 1 active for 50. Coordinates are in world pixels with y increasing downward. “Near” means less than 1 pixel away. Grounded means a standing, running or sliding ground state with zero vertical velocity.

Reach milestones in order. Each pays once. The challenge ends at the last milestone, the native exit, the first death or the 1,500-action limit. Earlier points are kept. Score and accumulated reward equal the points earned divided by 100. Success requires all milestones. The benchmark averages the five scores equally.

The game uses its native 30 Hz physics clock. The simulator waits for local assets to load before advancing the browser clock. After the character lands at spawn, play pauses between actions.

Read the RGB screenshot to time each move. Choose `wait` (no keys), `left`, `right`, `down`, `jump` (up), `jump_left`, `jump_right` or `slide` (right + down). These commands hold the arrow keys for up to 64 ms. Prefix any command with `tap_` for one 16 ms interval, including `tap_wait` to advance without pressing keys. Each submission costs one action. The simulator checks milestones and stopping conditions every 16 ms and releases the keys when the move or episode ends. A single short tap may end before the next physics update. World coordinates and native checkpoint records are private to the verifier.

## How to respond

Each decision provides the current RGB screenshot, legal action strings, your previous action, step, remaining actions and time left. The game waits for your reply while the wall clock runs. Return exactly one of the listed action strings, without quotes, code or commentary. The controller submits it and stops when the episode ends.
