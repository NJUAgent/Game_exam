# Factorio · Military science packs throughput

You control one factory in the original FLE Lab-play scenario. You start with the scenario's standard resources and one persistent Python REPL.

**Task.** Build a self-supplying factory with the FLE API. Aim to produce at least 16 military science packs automatically per 60 in-game seconds.

**Difficulty** Hard. Coordinate ammunition, grenades and walls across several research and manufacturing stages.

## Rules
- Reply with one fenced ```python block containing a single submission, or reply exactly FINISH to hand in the current factory. Do not add commentary. The controller passes only the block contents to the persistent FLE REPL. There is no local shell or file access.
- Each response uses one of 64 model decisions, including malformed, truncated and rejected replies. You have one hour, at most 64 accepted submissions, and no reset or undo. Reaching the production target does not end play.
- One block can use multiple native tools, assignments, conditionals and for loops. No imports or access to Python internals. Use print for feedback. The 120-second execution limit includes tool waits. Execution errors and timeouts consume a submission and preserve changes already made.
- You receive the tool reference and the current public state with the latest reply. Older turns are limited. Keep useful state in REPL variables. Check the remaining time and decisions before planning. Each model response is limited to 120 seconds and 4,096 tokens.

## Scoring
After hand-in the engine runs two tests without further control. Only machine production counts. Each minute is 3,600 game ticks.

- **Peak, 10 points.** Best 60-second output during native checks or the first five minutes of the untouched factory, divided by 16 and capped at 1.
- **Sustained output, 20 points.** The untouched factory runs for five game minutes without refilling or emptying any storage.
- **Automation, 70 points.** An empty replica keeps the buildings, layout, connections, recipes, research and remaining deposits. It has no player, stock, fuel or work in progress. It receives temporary electricity for three game minutes, then runs independently for five measured minutes. During measurement, new supplies at every recipe stage, including mined inputs, must cover 80 finished units for full credit. The least supplied ingredient's fraction of this requirement caps the automation fraction.

For each five-minute test the fraction is the smaller of total output divided by 80 and the sum of each minute's output capped at 12 divided by 60. Multiply each fraction by its point value. Full credit needs 80 units per test and at least 12 in each minute. Arrange automated removal of finished products to avoid blocking production.

## Feedback
`reward` is a native peak count, `native_goal` marks the milestone of 16, and `error_occurred` flags a REPL error. The tests run only after hand-in.

Use native technology IDs as strings with `set_research` when the FLE enum is missing or out of date. This build recognizes `"military-science-pack"`. A known technology can still be locked until its prerequisites are met.
