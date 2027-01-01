# Operate a railway

Compete against three RailwAI companies over ten game years. You may transport passengers and freight by rail.

- Earn `60 * min(1, max(0, P / 3000000))` points for your cumulative operating profit `P`. This is transport income less operating expenses such as running costs, maintenance and interest. Construction and vehicle purchases affect available cash but do not directly reduce `P`.
- Earn `40 / 3` more points for each rival whose final cumulative operating profit is strictly lower than yours. Ties earn no points against that rival. You can earn rank points even with a loss.
- Full credit requires at least $3,000,000 in operating profit and a strict lead over all three rivals.

## Rules

You start with $2,000,000 and no loan. Use only your own company's authenticated commands. Rail is the only allowed transport mode. There is no reset or command count limit. Only the final game state is scored. No submission file is required.

The company clock pauses during construction and inspection. Use `wait` with a positive integer `months` (at most 120) to advance the clock. You can also request `state` with no arguments, `events` with optional `limit` and `since`, or `finish` with no arguments. The server advances to the scenario end after finish or cutoff. Listed arguments give name, type, required flag and choices. The latest reply includes the result of your last request.

## Reply

An empty, malformed, multiline or truncated reply ends your control session and starts automatic settlement. An unknown command in a well-formed request returns an error.

Return one compact JSON command with an argument object, for example `{"cmd":"state","args":{}}`. Use at most 3500 characters. Reply on one line without explanations, code or Markdown fences.
