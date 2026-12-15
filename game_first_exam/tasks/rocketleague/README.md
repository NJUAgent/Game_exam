# Rocket League 2D · Three-kickoff matches

Write a controller for the car on the left. The pinned GameWorld single-player game has no built-in final whistle or difficulty setting. All matches use its original AI and physics. The benchmark varies the available time and boost, with three fresh native kickoffs at seeds 42, 43 and 44 per match. A kickoff ends at the first goal or after its action allowance. The public observation provides a screenshot, match score, period, step within the period and remaining boost allowance.

| Match | Actions per kickoff | Boost actions per kickoff |
|---|---:|---:|
| [open](rocketleague-open-i01-standard/) | 64 | 64 |
| [standard](rocketleague-standard-i01-standard/) | 52 | 24 |
| [limited-boost](rocketleague-limited-boost-i01-standard/) | 44 | 20 |
| [sprint](rocketleague-sprint-i01-standard/) | 38 | 16 |

Score a completed match by the agent's share of all goals. A 2–1 result earns two thirds. A scoreless match earns zero. If play stops early, add one to the denominator for each unfinished kickoff. The suite score is the mean of four matches × 100. The separate binary success flag records a completed win.

[Native goal](../../../docs/demos/rocketleague/first-goal.mp4) · [Conceded goal](../../../docs/demos/rocketleague/conceded-goal.mp4)
