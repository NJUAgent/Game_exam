# 404 Mission

This benchmark runs the [original 404 Mission](https://github.com/js13kGames/404-mission/tree/aab44ef3a6a79b193ab7353bb67cdb5fa4e3e9d5)
by Rodrigo Reyes (2020, GPL-3.0). The simulator downloads a SHA-256 verified source
archive and the TypeScript 5.8.3 compiler during build. It retains the source and
upstream license in the simulator. The public adapter contains no game artwork or bundled game.
The integration scripts build.cjs and engine.cjs are provided under GPL-3.0.

The original world and level generators, rooms, collectible and mine prefabs, player,
game balance and mission scene update run under Node.js 18 or later. The terminal
replaces Kontra canvas drawing, sound, menu transitions and key polling. The sprite
shim exposes the native properties and live/dead test. A seeded 32-bit LCG replaces
Math.random. A key hold ends after 40 pixels of movement, 20 updates or native
termination, whichever comes first. Each update represents 1/60 second.

Each of the ten exams starts a separate generated mission at normal oxygen and
speed. A fixed seed selects the opening, with no game balance changes. The symbolic
sonar exposes a local 19 by 15 tile region, and a benchmark locator lists unresolved
card positions across the whole map. Replays draw this view. These are explicit
interface changes from browser play. Recovering all cards wins. Each card supplies
an equal share of half the score and completion earns the other half. Average all
ten task scores and multiply by 100. See the [task index](../../tasks/mission404/README.md).

For local testing, run `python build.py` inside the benchmark directory or set
`MISSION404_ROOT` to the absolute path of a prepared native directory. Launch
`bash game_first_exam/tests/run.sh mission404` from the repository root.
The Docker simulator performs the same build before any agent connects.
