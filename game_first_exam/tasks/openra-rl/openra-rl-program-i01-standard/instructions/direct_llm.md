# Control OpenRA

Play nine live Red Alert matches on Singles, three each against the native Turtle, Normal and Rush bots. Build a base, manage your economy and defeat the opposing player. You receive the native player observation. Use actor IDs and map cell coordinates for orders. Conversation history resets between matches.

A match stops at a native result, 30,000 game ticks (20 game minutes) or 20 minutes of elapsed play, whichever comes first. The game continues while you decide. The last in-budget observation counts. A malformed reply or a missed 30-second callback deadline scores zero for that match. Your reply may include multiple orders. Check their effects in the next observation.

## Score

Each match earns 50 points for a win, plus both terms below. Losses, draws and timeouts earn no win points.

- Military efficiency gives `25 * kills_cost / (kills_cost + deaths_cost)`, or 12.5 when both costs are zero.
- Remaining assets give `25 * assets_value / (assets_value + 10000)`. Cash is excluded.

Each opponent contributes one third of your score. All three matches per opponent count equally. The all-wins flag is reported separately.

## Reply

A late reply is rejected and never applied to another turn. An empty, malformed, multiline or truncated reply forfeits this match. The remaining schedule continues.

Return a compact JSON array of native command objects conforming to the commands schema. Use `[]` to wait. Reply on one line without explanations, code or Markdown fences.
