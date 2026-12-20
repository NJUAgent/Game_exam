# Pingus

Choose when each penguin should dig, climb, build a bridge or jump to guide the group to the exit. These exams run the original [Pingus](https://pingus.github.io/) 0.7.6 game, built with Debian Bookworm patches from [source package 0.7.6-5.1](https://sources.debian.org/src/pingus/0.7.6-5.1/). The build downloads code and game resources from Debian's signed repository. The repository contains no game artwork or level files. The source package carries its upstream licenses and credits. The C++ bridge uses GPL-3.0-or-later. Reference schedules follow the corresponding bundled xskat replay events under the upstream license, converted to the public command format and checked against the current engine.

## Native behavior and adaptations

The bridge replaces the menu in PingusMain::start_game with a synchronous command loop. The original PingusLevel, Server, World, PinguHolder and ActionHolder still load the maps, release and move penguins, accept or reject jobs, apply terrain changes and count rescues. The game ticks only when a decision advances time. Positions use integer pixels. The public map groups collision pixels into 8 by 8 cells, keeping the largest native terrain code. Visual decoration and sounds are omitted. Replays show the observed terrain and positions at decision boundaries.

Each run stops at the first frame reaching the rescue quota, the end of play, the original map time limit or 12000 frames, whichever comes first. The simulator enforces the earlier frame limit without the post-game animation. The fixed level defines the initial physics. The suite seed identifies the instance and does not replace the game's random generator. Divide the number rescued by the target, up to a maximum score of 1. Penguins already rescued still count when time or actions run out. The suite score is the mean of the seven normalized scores multiplied by 100.

## Verification

The [task index](../../tasks/pingus/README.md) lists each objective and budget. Run `bash game_first_exam/tests/benchmarks/pingus/verify_harbor.command` from a Harbor 0.23.0 environment to exercise all reference routes and a losing control with live recordings.
