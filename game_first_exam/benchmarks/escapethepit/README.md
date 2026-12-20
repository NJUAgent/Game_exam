# Escape the Pit

Play the complete campaign in Mark Vasilkov's 2014 [Escape the Pit](https://github.com/mvasilkov/escape-js13k/tree/61bcf92b56250cf0a3d37017316522f427dff1fc). Every attempt begins at the original opening at depth 9. The only win is the native escape at depth 0.

## Native execution

The simulator bundles the unmodified `scripts/game.js`, `scripts/escapist.js`, `scripts/enemy.js`, `scripts/util.js` and `scripts/vendor/as.js` from revision `61bcf92b56250cf0a3d37017316522f427dff1fc` in one directory. See the [game license](UPSTREAM-LICENSE) and [A* license](ASTAR-LICENSE). The latter notice comes from [Brian Grinstead's javascript-astar](https://github.com/bgrins/javascript-astar/blob/4ed933ec11aac9f5d2a9df32e786cd210e28cd3a/LICENSE).

A private Node.js process loads those scripts once per episode. The bridge supplies inert browser elements and audio, sends one arrow key to `controls` and finishes the relevant transition callback synchronously. Original code determines every move, collision, throwback, spawn and exit. Random visual tilts do not affect gameplay. A turn against a wall still advances pursuit. After a red capture during its move, the new floor's blue snake can move in that same turn. At depth 3 the original red snake starts with its first tail segment on its head. Both behaviors are retained.

The service, adapter and JavaScript bridge each restrict inputs to four directions. Restart, direct level selection and the browser's debug shortcut are unavailable. The public state reports only the active room, depth goal and last event. The schematic recording shows the crossing on exit frames and the resulting depth on the side panel. It uses no original art, music or browser interface.

## Native comparison

The local cross-check used the original keydown and transitionend handlers with numerical arrow key codes in a separate JavaScript context. Across the full campaign and eight perturbed continuations from each floor, all 4,695 actions matched the adapter on player position, both ordered snakes, depth and the native win flag. The 73 traces include 299 exits and 203 captures. The native test suite checks a digest of the entire campaign trace, exact throwback and boundary turns, rejected shortcuts and time and action limits.

## Difficulty and scoring

Breadth-first search over the native player and ordered snake positions found the shortest capture-free crossings from each floor's initial state. The first three rooms take eight turns each. Depths 6 and 5 both require at least nine. Depth 4 requires eighteen, followed by eight, nine and ten. The campaign allows exactly the sum of these lengths. Captures consume turns and restore a previously crossed floor. The simulator grants no free retries.

The game has no numerical reward. The adapter grants one ninth on each first crossing. The isolated verifier checks the recorded exits and captures for ordering, possible direction and crossing distance, and checks the native win flag against depth zero. It rejects skipped floors and actions after completion. It relies on the trusted simulator for movement and pursuit.

## Standard evaluation

Escape all nine floors in 87 actions. Each new floor cleared earns 1/9. Score equals (9 − lowest depth reached) / 9. Captures preserve credit and clearing a floor again adds nothing. Step rewards track increases in score. The [campaign](../../tasks/escapethepit/README.md) starts at seed 42.

Run `bash game_first_exam/tests/benchmarks/escapethepit/verify_harbor.command` to verify the reference route, zero control and recordings.

Version 4.1.0 changes only the agent deadline for escape to 45 seconds. Native rules, scoring and decision limits are unchanged. The deadline includes planning, API latency and client calls. Compare scores only at the same budget.
