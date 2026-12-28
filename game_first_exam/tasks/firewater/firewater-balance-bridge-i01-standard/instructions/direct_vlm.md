# Forest Temple · Level 14

Complete Forest Temple level 14 with both characters.

The upstream game selects a fixed map by level and does not accept a seed. The task uses `seed = 0` as a placeholder. GameWorld always reports its default value of 42.

Time the jumps over the green pool, climb the air shaft and use the tilting bridge to reach the high ledge. Only the native level-completed event at the matching exits earns one point. Death or an unfinished level earns zero. Diamonds do not add points.

The game pauses between actions. Each of your 800 actions is a pair of moves separated by a slash, Fireboy first. Choose wait, left, right, jump_left or jump_right for each role. For example, wait/jump_left holds Fireboy still while Watergirl jumps left. Inputs are held for six native updates (about 0.1 seconds). Fireboy is safe in red lava, Watergirl in blue water. Green liquid endangers both.

## How to respond

Each decision provides the current RGB screenshot, legal action strings, your previous action, step, remaining actions and time left. The game waits for your reply while the wall clock runs. Return exactly one of the listed action strings, without quotes, code or commentary. The controller submits it and stops when the episode ends.
