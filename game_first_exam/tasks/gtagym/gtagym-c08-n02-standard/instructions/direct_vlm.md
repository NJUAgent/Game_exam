# GTAVBench · Single episode

Fly the fixed-wing aircraft along the designated aerial route while following your companion, and approach within 60 meters of their aircraft. Then follow the approach route to land on the designated runway, reduce throttle, and remain stationary for two seconds.

Use the current screenshot and your recent actions. The goal above applies throughout the episode.

## Controls

Submit one JSON object on a single line. Use at most 3,500 characters. Each object needs a `keys` array, which may be empty. These are examples of independent inputs.

- `{"keys":[{"key":"w","duration_seconds":0.4},{"key":"a","duration_seconds":0.1}]}`
- `{"keys":[],"mouse":{"move":{"dx":42,"dy":-8}}}`
- `{"keys":[],"mouse":{"buttons":[{"button":"left","event":"down"}]}}`
- `{"keys":[],"wait_seconds":0.2}`

Keys start together and each lasts more than zero and at most one simulated second. The longest sets the turn duration. Repeat a key on the next turn to continue holding it. Use each key at most once. With empty keys, a mouse-only turn needs no wait. Use `wait_seconds` only with empty keys, in the same duration range.

A relative mouse move uses positive `dx` to the right and positive `dy` upward. Stay within ±640 horizontally and ±360 vertically. You may replace `move` with `"scroll":{"direction":"up","steps":2}` inside `mouse`. Use `up` or `down` and 1–6 steps. Include at most one `down` or `up` event per button (`left` or `right`). A held button stays down until released.

Use `w`, `a`, `s`, `d` to move. Turn with the mouse on foot and hold `Shift` to run. Use `f` to enter or exit a vehicle. When driving, use `w` for throttle, `s` to brake or reverse, `a` and `d` to steer and `Space` to brake. Other available keys are `Control`, `e`, `q`, `c`, `v`, `g`, `Numpad4`, `Numpad5`, `Numpad6` and `Numpad8`. Follow on-screen prompts for contextual actions.

In flight, `w` and `s` change throttle or lift. `a` and `d` control yaw. `Numpad5` pitches up and `Numpad8` pitches down. Bank with `Numpad4` and `Numpad6`. Toggle retractable gear with `g`. The mouse turns the view independently.

## Score and limits

You have one episode and up to 300 submissions. Only native success earns 100 points. Failure, an unfinished episode or running out of time or actions without success earns zero. The game can also end earlier under its own mission rules. Game time advances through actions while the real time budget continues during planning.

A rejected in-game action consumes a submission and keeps the same view.

## Reply

An empty, multiline, truncated or non-object-shaped reply ends control. An in-game rejection of a submitted object still costs one submission.

Return only a compact JSON object with one input. Reply on one line without explanations, code or Markdown fences.
