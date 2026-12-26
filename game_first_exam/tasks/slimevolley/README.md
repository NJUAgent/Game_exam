# SlimeVolleyGym

One frozen standard match in native `SlimeVolleyNoFrameskip-v0`. The agent controls the right player using native 168×84 RGB frames and the six native discrete controls. The unmodified built-in RNN controls the left side. The host records the match through the shared standard service.

The [pinned Apache-2.0 source](../../benchmarks/slimevolley/SOURCE.json) is installed into the simulator from a hash-checked archive. It uses the native four-value Gym interface and OpenCV headless. The adapter caches native frames, translates the native ending into life exhaustion or the 3000-frame limit, and leaves the separate Harbor wall-clock cutoff to the shared service.

The primary score is native net points. A completed match with positive net points counts as a success. At an earlier cutoff, net points still count. The offline oracle replays a fixed action list generated using the native state-space baseline on the right. It verifies the match, client and grader without representing a pixel policy.

## Entry points

Suite 1.3.0 registers one standard task through the shared client contract. A `coding` agent can inspect PNGs and drive GameClient in a loop. A `direct_vlm` agent receives one current PNG, the legal actions, previous action and public counters. It replies with one action name. Use a vision-capable model for live runs. The two routes share the same native frames, six actions and 1,200-second wall budget. Waiting consumes time but advances no frames.

The game has no text observation for `direct_llm` and no real-time canvas or pointer actions for `cua` or `cua_viewer`. The separate two-phase workflow requires `coding` because it evaluates a frozen Python file.

The simulator advances one native 1/30-second tick per action. There is no frame skipping, reward shaping or game-rule change. Only the pixel observation is exposed. Internal player vectors, rewards, RNG and the opponent policy state remain private. The shared recorder encodes the initial frame and each accepted step at 6 fps. Playback therefore takes five times the simulated game time.

## Exam budgets

| Mode | Agent or practice budget | Scored controller budget |
| --- | ---: | ---: |
| Standard | 1,200 s for one scored match | Included in the agent budget |
| Two-phase | 1,200 s across practice scenarios A and B | 240 s for one scored match on a separate hidden seed |

Run `harbor run --game-suite slimevolley --standard --list` to view the frozen task. See the [two-phase runner guide](../../../docs/slimevolley_exam.md) for running the practice and scored phases.

## Final scores

Scores are shown as agent–opponent. The primary metric is points won minus points conceded. The standard GameRecords report puts the scoreline in `game-report/REPORT.md` and `summary.json`. The two-phase runner records it in `exam.json` as `official.scoreline`.

The score ranges from −5 to +5 without normalization. This is single-agent play against a fixed opponent. Compare higher net points within the same task, seed, route and budget. Equal scores tie. A tied or incomplete match earns no win. With one task the benchmark score equals its net points. The shared `family_macro` reducer averages scores within each family and weights complete families equally. A missing or invalid trial leaves the official macro score unset. Report practice-assisted results separately.

## Historical model runs

The DeepSeek Flash runs below used Codex with earlier instructions and the same budgets. Each row represents one trial. The two modes used different scored seeds.

| Mode | Final score | Net points | Scored frames | Outcome |
| --- | ---: | ---: | ---: | --- |
| Standard | 0:5 | −5 | 653 | Life exhaustion |
| Two-phase | 0:5 | −5 | 652 | Life exhaustion, all frames controlled by the submitted script |
