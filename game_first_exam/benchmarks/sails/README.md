# Sails · Outpost trading

[Original game](https://play.js13kgames.com/sails/). For local tests install Node and the Python requirements and run `python runtime_files.py "$SAILS_PATH"` with SAILS_PATH set to an empty directory. Docker verifies the published page at build time.

The bridge invokes the original outpost inventory and pricing code before sprite creation and the quantity and confirmation logic before drawing. Fixed market seeds, a five-commodity filter, at least three listings per port, direct travel and batch orders replace free sailing, encounters and the interactive menu. Every run starts with 2,000 cash at port 0. Prices stay fixed. Stocks and affordability change after each trade. Buying must leave positive cash, and each order is capped at 99 units.

## Progression

The first two scenarios require cash, travel and an empty hold. The third adds a timed delivery with a specific manifest and cash window. These first three exams show the full price table from the start.

## Portfolio challenges

The final nine exams add an adapter survey before trading. Only the current port's listings are visible during both phases. Each other entry in the public ports list is null. Agents start at port 0 and can record its quotes immediately. They may inspect the other ports in any order. Returning to port 0 after inspecting all ports opens trade. Survey purchases and sales are ignored. All actions, including the return to port 0, consume decisions and wall-clock time.

The visited list tracks the current phase only. Trading starts with port 0 visited, an empty hold, 2,000 cash and all opening stocks intact. Each scenario adds enough decisions for a complete survey in addition to its trading budget. Revisiting ports during the survey leaves fewer decisions for trading.

Each challenge specifies a terminal balance floor, final port, cargo, minimum visits during trade and the following settlement objectives. There are no intermediate sale requirements.

- Compute each commodity's stock change at every port from the original quotes. An increase represents net deliveries to a customer, a decrease represents net purchases from a supplier. Same-port round trips cancel.
- Multiply each change by the local price and sum over ports to determine that commodity's profit. A commodity qualifies only when it has positive profit and none remains aboard.
- Rank qualifying profits from highest to lowest and compare them to the published floors. Each rank requires a separate commodity. The first challenge requires two profitable commodities, the last four require all five.
- Sum the positive stock changes across qualifying commodities for the delivered volume. Count distinct supplier ports, customer ports and the union of both sets. Visiting a port without a qualifying trade only contributes to the visit count.

The ledger updates after each order. Reopening a position removes that commodity's contribution until the hold is cleared again. The ending cash target includes the cost of any required reserve cargo.

## Verification

The verifier checks a digest of the starting quotes and independently reconstructs the survey, its transition to trading, purchases, sales, inventories, visits and the settlement ledger from the sealed action history for the timed and portfolio tasks. The simulator still invokes the native JavaScript market handler. Reference routes were checked against this handler. They leave room for alternative plans and do not determine the accepted order of trades. Replays respect the local quote restriction and show survey progress, cargo and either the sale deadline or a summary of the portfolio.

## Standard evaluation

Each of the [12 exams](../../tasks/sails/README.md) starts independently with seed 42. Finish within both the action and time limits to earn 1 point. Otherwise the score is 0. Each exam contributes 1/12 of the suite score. The time limit starts when the agent session begins. The simulator also checks time from its first observation or action. Agent setup, image build and post-run verification are outside the agent budget.

Run `bash game_first_exam/tests/benchmarks/sails/verify_harbor.command` with the project Harbor environment active and Docker running. This checks all 12 wins, a losing control and recordings without a model call.
