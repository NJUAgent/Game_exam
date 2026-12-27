# Pac-Man · 3 independent games

Write a controller that plays using RGB screenshots and four directions or wait. The native seed changes the ghost trajectories. Each row has the same scoring rule.

Every full 200 native points earns 10 percentage points, capped at 100. For example, 590 gives 20, 1000 gives 50 and 2000 gives 100. The run ends at 2000, at native game over or after 240 actions. Your earned bands survive game over and unfinished play. The final suite score is the arithmetic mean across seeds.

| Native seed | Reference |
|---|---|
| [42](pacman-seed-42-i01-standard/) | [GameClient route](pacman-seed-42-i01-standard/solution/route.json) |
| [43](pacman-seed-43-i01-standard/) | [GameClient route](pacman-seed-43-i01-standard/solution/route.json) |
| [44](pacman-seed-44-i01-standard/) | [GameClient route](pacman-seed-44-i01-standard/solution/route.json) |

[Native gameplay](../../../docs/demos/pacman/score-2000.mp4) · [Ghost collision](../../../docs/demos/pacman/ghost-collision.mp4)

The verifier reads the trusted score, checks it against accumulated native increments and computes the completed score bands. The primary metric is `score_fraction`. The binary flag `success` tracks reaching the cap only.

The [pinned GameWorld page](https://github.com/gameworld-project/GameWorld-Games/tree/e5ddb16df85b91a1d17bb0577621cc7c5e65d738/benchmark/23_pacman) supplies gameplay, rendering, score and game over. It reports a death when its game-over screen appears. Each move samples the game every 50 ms for up to 500 ms. At game over the native terminal flag takes precedence. A score of at least 2,000 in a live game instead triggers `policy_stop`. The verifier checks these cases separately and keeps the full score even when the last action crosses a band boundary.
