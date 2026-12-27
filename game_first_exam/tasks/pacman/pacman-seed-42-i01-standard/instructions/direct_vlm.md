# Pac-Man · Native score

Maximize the native Pac-Man score in one game with seed 42. Collect pellets and avoid ghosts. Eat a power pellet to hunt vulnerable ghosts. You receive an RGB screenshot after each action. An action holds the chosen arrow key for up to ten 50 ms intervals. The game pauses between submissions. The wait action releases the keys while the game continues.

Every full 200 native points earns 10 percentage points, capped at 100. For example, 590 gives 20, 1000 gives 50 and 2000 gives 100. The exam stops at the first check with at least 2000 points even if native play could continue. Native game over or the limit of 240 actions also ends the run. The simulator records each change in native score as reward. Your earned bands survive game over and unfinished play. The final suite score is the arithmetic mean across seeds.

## How to respond

Each decision provides the current RGB screenshot, legal action strings, your previous action, step, remaining actions and time left. The game waits for your reply while the wall clock runs. Return exactly one of the listed action strings, without quotes, code or commentary. The controller submits it and stops when the episode ends.
