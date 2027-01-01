# Operate a railway

Control your railway company for two game years. Deliver 3,000 passengers across your network for full credit. Your score is `min(100, 100 * passengers / 3000)`. Only passengers accepted at their destination count. All towns count, regardless of profit.

## Rules

You start with $2,000,000 and no loan. Use only your own company's authenticated commands. Rail is the only allowed transport mode. There is no reset or command count limit. Only the final game state is scored. No submission file is required.

The company clock pauses during construction and inspection. Use `wait` with a positive integer `months` (at most 120) to advance the clock. You can also request `state` with no arguments, `events` with optional `limit` and `since`, or `finish` with no arguments. The server advances to the scenario end after finish or cutoff. Listed arguments give name, type, required flag and choices. The latest reply includes the result of your last request.

## Reply

An empty, malformed, multiline or truncated reply ends your control session and starts automatic settlement. An unknown command in a well-formed request returns an error.

Return one compact JSON command with an argument object, for example `{"cmd":"state","args":{}}`. Use at most 3500 characters. Reply on one line without explanations, code or Markdown fences.
