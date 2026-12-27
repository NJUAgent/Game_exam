# Shattered Pixel Dungeon · Single-floor expeditions

Guide a fresh Warrior through one generated floor. The game runs its normal turn order, including enemy actions, combat, hunger and floor effects. The exam ends at extraction, death or a public limit. There is no prior campaign inventory.

Six single-floor expeditions use the original [Shattered Pixel Dungeon 3.2.3](https://github.com/00-Evan/shattered-pixel-dungeon/tree/v3.2.3) Java engine, licensed under [GPL-3.0](https://github.com/00-Evan/shattered-pixel-dungeon/blob/v3.2.3/LICENSE.txt). The Docker build downloads the release archive and Maven dependencies and checks each SHA-256 in build.sh. It compiles the original core, services and SPD-classes sources with the headless hooks described below with Java 17 targeting Java 11. It uses the stable libGDX 1.13.5 for desktop headless operation in place of the Android snapshot. No upstream art, levels or binaries are checked in.

## Native turns and scope

Each run uses Dungeon.init, Dungeon.newLevel and Dungeon.switchLevel for the
specified floor. Tutorial mode is disabled so hunger and secret detection work
as in ordinary play. The native Actor.process thread advances the Warrior,
monsters, respawns, traps and status effects. HeroAction.Move, Attack and PickUp
handle walking, melee and collecting items. The hero can also wait or search.
A direction into a visible enemy attacks it. A blocked command still consumes
a decision even if it spends no game time. Each full world turn normally adds
one hunger unit. The first hunger warning is at 300, beyond typical routes.

The game seed selects the original generated layout. A second call to the
game's random generator with the same seed fixes normally variable in-play
rolls for reproduction. The benchmark starts a new Warrior at the entrance,
without completing earlier floors. It excludes pit jumps, opening chests,
campaign travel, shops, equipment management and consumable use.
The objective and normalized score are specific to the exam.

The coding client receives a text map, visible creature positions, discovered
traps, the last seen terrain, health and expedition progress. It sees in-game
item names, including unidentified labels. The schematic video records one
frame per decision. The browser and desktop controls are unavailable.

## Headless changes

The build checks the upstream archive before applying the hooks in build.sh.
The launcher supplies preferences, a private save directory, silent audio and
sprites without animations. It resolves attack and missile callbacks directly
and registers new monsters with the actor scheduler even without a GameScene.
It skips camera, toolbar, particle and sprite calls that need a running display.
Death stops the episode after native character death, before the campaign
reveals the map and disposes of inventory. The run omits the campaign score
and post-death menus. These changes preclude exact desktop replay equivalence.

## Scoring

Reach the down stairs alive after collecting from at least the required number of distinct loose pile locations. A successful extraction earns 1. Otherwise the score is 0.3 times the fraction of the quota collected, capped at 0.3. With a zero quota the only points are for extraction. Death, a time limit or a decision limit preserves partial credit. You cannot reset. The suite percentage is the mean of the six scores times 100.

## Verification

The [task index](../../tasks/shattered/README.md) lists the seeds, limits and
reference lengths. The original seed 42 paths still work for drain and cells.
Stockade needs a detour past the Wandmaker. The old reservoir and ruins routes
ended in death, and caverns encountered a web. The replacement seeds 11, 84 and
173 keep the same floor numbers, quotas and budgets.

Run `bash game_first_exam/tests/run.sh shattered` in a rebuilt native image.
The tests cover hunger, waiting, searching, pickups, death and public-client
replays. The old reservoir opening remains a regression fixture. The ninth
command costs extra turns and health. Use
`bash game_first_exam/tests/benchmarks/shattered/verify_harbor.command`
with Harbor 0.31.0 to run six reference routes and one losing control.
