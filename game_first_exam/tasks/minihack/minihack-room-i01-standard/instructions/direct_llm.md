# MiniHack · MiniHack-Room-5x5-v0

Move your character (`@`) onto the down staircase (`>`) in a lit 5×5 room. A dot (`.`) marks floor. There are no monsters or traps. Stepping onto the staircase completes the task automatically.

## What you see

The 9×9 text map moves with you. Your character is at its center, row 4 and column 4 counting from zero. North is up and east is right. The map follows NetHack's sight and memory rules. The matching `glyphs_crop`, `colors_crop` and `specials_crop` arrays give symbol IDs, colors and display flags. The first two entries of `blstats` give your absolute map coordinates. You also receive the current game message.

Each turn includes the legal actions, your previous action if any, the number of actions taken (`step`) and seconds left (`time_left_s`). A null `steps_remaining` means there is no additional action cap beyond the native limit below.

## Actions and score

Choose one compass direction from `N`, `E`, `S`, `W`, `NE`, `SE`, `SW`, `NW`. Each accepted action counts, even if blocked. You have one episode with no reset or undo. Reaching the staircase before the time cutoff and in fewer than 100 actions earns **100 points**. Action 100 ends the episode even if it reaches the staircase. All other outcomes earn **0 points**.

The supplied controller submits each move and stops when the episode ends. Reply with exactly one uppercase direction, for example `E`. Omit quotes, punctuation, code and explanations.
