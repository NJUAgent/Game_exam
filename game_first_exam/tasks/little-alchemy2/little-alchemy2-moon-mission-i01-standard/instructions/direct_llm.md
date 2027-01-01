# Little Alchemy 2 · Moon Mission

Start with water, fire, earth and air. Collect the following targets in any order during the same episode.

## Rules

| Target | Points |
|---|---:|
| `moon` | 10 |
| `rocket` | 15 |
| `space station` | 20 |
| `astronaut` | 20 |
| `moon rover` | 35 |

Each target scores once. Other discoveries give no points. Reaching all targets ends the episode with 100 points. There is no speed bonus.

You have one episode, at most 100 combinations and no resets. Ending your session early or running out of time keeps the credit already earned. No file submission is required.

## Combining

- Submit two names from the settled inventory or the upcoming unlocks separated by one `+` (at most 256 characters). Order is irrelevant. You may use a name twice. Ingredients stay in the inventory.
- Each accepted pair spends a step, including a failed combination, an unavailable ingredient or an old result. A format rejection ends your session without spending another step. A pair may yield several products across repeated attempts, one new direct result at a time.
- `last` is initially null. `last.match` indicates a matching recipe, even if its result is already owned. `last.added` lists items actually added during this step.
- When your inventory reaches 50 or 100, the next accepted pair first unlocks metal or time if missing. You can use that item in the pair. The last feedback field `last.next_unlocks` lists these upcoming ingredients. Reading the inventory, stopping or exhausting your action budget gives no extra unlock.

## Reply

An empty, multiline or truncated reply, or one rejected by the input format check, ends your session. The game grades the state reached so far.

Return only `first element+second element` using the exact element names. Reply on one line without explanations, code or Markdown fences.
