# Rocks and Diamonds

The tuero/rocksndiamonds headless engine runs fixed classic_boulderdash levels. The patch fixes the AI RNG seed at 42, installs a pipe controller and reports native success or failure. The original three routes use the upstream simple_pathing controller. Additional routes were found through search and manual play, then replayed through the public controller. The last board is the last decision point, annotated with the native result.

## Interface

The grid tiles are row-major, player is [x,y] and needed counts remaining gems. 0 empty, 1 diggable sand, 7 closed exit, 13 steel, 56 diamond, 105 wall, 106 rock. Move with up, down, left, right or noop. Rocks and gems fall when unsupported. Quarry, cavern and labyrinth use levels 000, 040 and 042 respectively.

The new mineNNN families use native level NNN. Codes 78 and 79 mark butterflies and fireflies. Contact is lethal. A crushed butterfly can leave diamonds. Code 107 indicates the open exit. Boulders can be pushed horizontally when there is space. Transition states can occupy cells for several ticks.

The standard agent writes code against GameClient. Only structured observations are public. The game advances on requests and has no reset. The video is spectator evidence.

## Evaluation

Collect the required diamonds and enter the open exit alive. The verifier checks the simulator result and reports a binary win. [Scenarios and replays](../../tasks/rocksndiamonds/README.md) cover the fixed openings. Reference runs check reproducibility. They do not estimate generalization or model strength.

From the repository root, run `harbor run --game-suite rocksndiamonds --standard --list` for discovery. Run `bash game_first_exam/tests/benchmarks/rocksndiamonds/verify_harbor.command` for all oracles and a losing control. No model key is needed.

Simulator dependencies use the Tsinghua PyPI mirror with a 90-second read timeout. The native test image defaults to PyPI and accepts --build-arg PIP_INDEX_URL for other networks.

## Difficulty progression

The added caves include navigation around falling rocks, increasingly large gem quotas in guarded rooms, converting a butterfly into diamonds, tight runs against moving enemies and collection in mazes. In the five guarded-room variants the native layout repeats with different requirements, from four to eight gems. The selected openings all have distinct native assignments. Every cave has its own verified route and a 600-second agent budget. For each new cave, its move limit is 125% of the route length plus 15 decisions, rounded up to a multiple of five. Each cave contributes one equal share of the suite score.
