# Pac-Man · Native score bands

The pinned GameWorld `23_pacman` browser snapshot runs with frozen browser time between inputs. Each arrow or wait action advances at most half a second. The simulator configures the game's built-in seed storage before startup and verifies the seed reported by its API. The agent observes the native RGB screenshot.

Every full 200 native points earns 10 percentage points, capped at 100. For example, 590 gives 20, 1000 gives 50 and 2000 gives 100. The run ends at 2000, at native game over or after 240 actions. Your earned bands survive game over and unfinished play. The final suite score is the arithmetic mean across seeds.

This is an integration task based on the first GameWorld score threshold, not a claim of reproducing the GameWorld leaderboard. The source is https://github.com/gameworld-project/GameWorld-Games/tree/e5ddb16df85b91a1d17bb0577621cc7c5e65d738/benchmark/23_pacman ; see `RIGHTS.md` in that directory.
