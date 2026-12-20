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
