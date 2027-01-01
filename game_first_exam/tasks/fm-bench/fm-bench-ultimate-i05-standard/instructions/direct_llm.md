# FM-Bench · Ultimate management

Manage one football club through 20 seasons against 15 scripted rivals who all use the hard policy. Start with a squad draft. Maximize the final composite score by competing for honors, adding net worth and building squad value.

## Rules
- The world advances only when you call `advance`. There is no restart.
- Each stop permits 8 native queries and 4 transfer negotiations, reset by a successful `advance`. The service allows 20,000 submissions in the episode.
- Net worth and squad value use inflation-adjusted season snapshots. The board sets stricter targets, has less patience and penalizes financial trouble more heavily. Your first firing or administration ends the run without revival. Positive scores are discounted for early settlement. Stopping early settles the club as abandoned. A negative score remains negative.
- The live score is `s_final`. For the exam, each run earns `100 * min(1, max(0, s_final / 104.75))` points.

## Tools

- Submit a one-line JSON string with `tool` and an `args` object. Limit it to 3,500 characters and keep the encoded HTTP request within 4,096 bytes.
- Draft with `get_draft_pool` and `submit_draft`. Submit at least the stated minimum picks including a goalkeeper within the budget, then call `advance` with empty arguments. Transfer bids are sealed.
- Check `reply.ok`. On success, read `reply.data` for ordinary tools or the new `packet` for `advance`. On failure, inspect `reply.error`. A rejected tool call still consumes a submission. Invalid native query or negotiation arguments may also use the corresponding budget.

The current decision packet and last reply are provided each turn. Your conversation starts fresh at each new stop. Use the native notes tool for persistent plans.

## Reply

An empty, multiline or truncated reply, or one rejected by the input format check, ends your session. The game grades the state reached so far.

Return exactly one compact JSON object of the form `{"tool":"name","args":{}}` with a listed tool and its arguments. Reply on one line without explanations, code or Markdown fences.
