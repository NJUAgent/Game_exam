# Shattered Pixel Dungeon · Static scouting

This single-floor variant measures route planning with partial visibility. The hero flies and the actor scheduler is paused. Enemies, hunger, combat and ground traps pose no risk. The symbolic map uses native field of view. You are graded only on sampling distinct piles and reaching the stairs, independent of campaign survival.

Six single-floor expeditions use the original [Shattered Pixel Dungeon 3.2.3](https://github.com/00-Evan/shattered-pixel-dungeon/tree/v3.2.3) Java engine, licensed under [GPL-3.0](https://github.com/00-Evan/shattered-pixel-dungeon/blob/v3.2.3/LICENSE.txt). The Docker build downloads the release archive and Maven dependencies and checks each SHA-256 in build.sh. It compiles the original core, services and SPD-classes sources unchanged with Java 17 targeting Java 11. It uses the stable libGDX 1.13.5 for desktop headless operation in place of the Android snapshot. No upstream art, levels or binaries are checked in.

## Scope

The expedition isolates reconnaissance and route planning from combat. Each task starts a fresh Warrior at the entrance to one seeded floor. Dungeon.init and Dungeon.newLevel generate its rooms, doors and piles. Hero.move handles adjacent movement to passable cells, including automatic doors, and Level.updateFieldOfView determines what enters the public map. A flying scout avoids pressure plates and ground effects. The actor scheduler is paused, so enemies, hunger, time effects and combat do not participate. Only normally passable cells are legal, even while flying. The launcher replaces desktop preferences, audio and profile persistence with isolated defaults. The visual replay is a diagram of discovered terrain.

The take command invokes Heap.pickUp on a loose pile and records a sample in the expedition pack. Only the first item per tile counts. Chests, sales, equipment management and consumable effects are outside this mode. Items are reported by type once picked up. There is no persistent inventory between tasks. The objective is to reach the down stairs after meeting the quota. The suite covers exploration and scavenging, and makes no claim of a full campaign clear.

## Scoring

A completed expedition earns 1. Before extraction, each distinct pickup earns 0.3 divided by the quota up to a maximum of 0.3. The navigation-only opening has no partial credit. Time and decision limits preserve the current partial score. The suite percentage is the arithmetic mean across the six tasks multiplied by 100.

## Verification

The [task index](../../tasks/shattered/README.md) lists each objective and budget. Run `bash game_first_exam/tests/benchmarks/shattered/verify_harbor.command` from a Harbor 0.23.0 environment to exercise all reference routes and a losing control with live recordings.
