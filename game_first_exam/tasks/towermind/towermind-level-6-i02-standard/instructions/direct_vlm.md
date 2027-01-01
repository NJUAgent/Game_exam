# TowerMind · Defend the base

Defend the base until the game ends. Minimize enemies reaching it. Play one episode with no reset or undo. You receive the native player JSON at every decision. You also receive the current 512 × 512 RGB camera view. Pixel positions start at the top left.

## Scoring
Each remaining base health point at game over is worth 5 exam points (maximum 100). Each enemy reaching the base costs one health point. The base starts with 20 health. Finish with at least one health point to win. Wave progress, native rewards and action validity are reported separately and do not affect your score.

## Actions

Submit `x y action_type` using coordinates in [-3, 3] relative to the map center. These are game coordinates on the ground plane.

| Type | Action |
|---|---|
| 0, 1, 2 | Build an archer, magician or knight tower |
| 3, 4 | Upgrade or sell a tower |
| 5, 6, 7 | Move a knight assembly point, wait or send reinforcements |
| 8, 9, 10 | Move the hero, activate the hero skill or increase hero health capacity |
| 11 | Display tower range |

## Reply

An empty, malformed, multiline or truncated reply ends your control session. Automatic waits then continue to game over.

Return exactly three space-separated numbers `x y action_type`, including coordinates for a wait. Use a whole number for the action type. Reply on one line without explanations, code or Markdown fences.
