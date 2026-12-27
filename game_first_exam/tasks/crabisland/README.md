# Crab Island · Resource challenge

This variant tests collecting and building on a fixed island. The original game has no resource finish line. The Exam stops at the first decision boundary that meets all targets, or on death. Choose a hold of 1 to 16 native updates per decision. Shorter holds improve precision but cost more decisions for the same travel time. You see numeric positions and nearby objects instead of the rendered terrain. The native tile refresh runs on every update.

Check the island's supplies, placed blocks and remaining health. Each of the 9 tasks earns 1 for completion and 0 otherwise. The suite reports their mean.

| Exam | Goal | Decisions | Seconds | Reference |
|---|---|---:|---:|---|
| 1. [grove](crabisland-grove-i01-standard/) | Hold at least 2 wood with at least 89 health. | 17 | 165 | [Win](../../../docs/demos/crabisland/grove-win.mp4) |
| 2. [inlet](crabisland-inlet-i01-standard/) | Hold at least 1 wood with at least 89 health. Build at least 2 distinct blocks. | 16 | 153 | [Win](../../../docs/demos/crabisland/inlet-win.mp4) |
| 3. [dune](crabisland-dune-i01-standard/) | Hold at least 2 wood with at least 87 health. Build at least 3 distinct blocks. | 24 | 141 | [Win](../../../docs/demos/crabisland/dune-win.mp4) |
| 4. [tidal](crabisland-tidal-i01-standard/) | Hold at least 3 wood with at least 87 health. Build at least 4 distinct blocks. | 30 | 129 | [Win](../../../docs/demos/crabisland/tidal-win.mp4) |
| 5. [palms](crabisland-palms-i01-standard/) | Hold at least 2 wood with at least 83 health. Build at least 5 distinct blocks. | 35 | 117 | [Win](../../../docs/demos/crabisland/palms-win.mp4) |
| 6. [shore](crabisland-shore-i01-standard/) | Hold at least 5 wood with at least 84 health. Build at least 4 distinct blocks. | 39 | 105 | [Win](../../../docs/demos/crabisland/shore-win.mp4) |
| 7. [timber](crabisland-timber-i01-standard/) | Hold at least 4 wood with at least 82 health. Build at least 6 distinct blocks. | 45 | 93 | [Win](../../../docs/demos/crabisland/timber-win.mp4) |
| 8. [reef](crabisland-reef-i01-standard/) | Hold at least 6 wood with at least 82 health. Build at least 4 distinct blocks. Catch at least one crab. | 48 | 81 | [Win](../../../docs/demos/crabisland/reef-win.mp4) |
| 9. [camp](crabisland-camp-i01-standard/) | Hold at least 9 wood with at least 79 health. Build at least 4 distinct blocks. | 51 | 69 | [Win](../../../docs/demos/crabisland/camp-win.mp4) |

[Loss control](../../../docs/demos/crabisland/grove-loss.mp4) · [Engine and setup](../../benchmarks/crabisland/README.md)
