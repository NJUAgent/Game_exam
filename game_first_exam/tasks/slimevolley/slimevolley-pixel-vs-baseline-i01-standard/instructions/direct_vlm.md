# SlimeVolleyGym · Pixel match

You control the right slime against the computer on the left. Make the ball land in the left court. Play one match with no reset or undo.

## What you see
Each decision gives you the current 168×84 RGB frame and a message with the accepted action count (`step`), `time_left_s`, legal `actions` and `previous_action` (initially null). `steps_remaining` is null. There is no numeric score or reward.

Each side starts with five lives. Coins show spare lives, yours in the upper right and the opponent's in the upper left. Four coins mean five lives. Zero coins can mean one life left or elimination. On a scoring frame the ball is already back at center.

## How to play
Reply with exactly one action name, without quotes or explanation. An invalid response ends play.
- `left` moves toward the net and `right` toward the outer wall. You stay on your half. Horizontal input works in midair.
- `jump` jumps straight up. `left_jump` and `right_jump` combine movement and jump. Takeoff requires ground contact. Hitting the ball is automatic.
- `idle` gives no input. The ball stays still for the first 30 frames of each serve, including the opening. Players can move and frames count.

Each accepted action lasts one frame. The game waits for your reply while the session clock runs. Play ends at zero lives on either side or after 3,000 frames. The last frame counts.

## Scoring
Each landing costs that side one life. Add +1 for a left landing and −1 for a right landing (total −5 to +5). Finish the match ahead to win. Stopping early or timing out preserves your current score but earns no win.
