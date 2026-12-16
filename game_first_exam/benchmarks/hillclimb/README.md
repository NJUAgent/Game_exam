# Hill Climb Racing Env

[Alex Zheng's GPL-3.0 Gymnasium environment](https://github.com/alexzh3/hillclimbracing/tree/a696c230e6cc68c34803768b10c18e78ccbdb66a)
supplies the driver, car, terrain generation, contacts, termination and per-frame distance reward. The source archive is checked before installation. The simulator runs offline after build. This benchmark evaluates that open-source environment, independently of the commercial mobile game.

One decision holds a discrete pedal for up to six native ticks at 60 Hz. An exam finish line stops play early, as do native driver death and the native stuck limit. Rewards sum the native rewards within each hold. The primary metric is the fraction of five distance checkpoints reached, with the finish checkpoint requiring a living driver. The score uses the engine's maximum whole-metre distance since spawn, so reversing and driving back cannot earn the same checkpoint twice. All nine courses contribute equally.

Besides the Gymnasium observation, the client gets body velocity, pitch and pitch rate, a short local road profile, the odometer, tick count and finish distance. Replays draw the original ground, car and driver on a headless Pygame surface at half resolution. The renderer has its own scaled geometry cache. No driver model or game source is copied into the agent workspace.

The engine resets the terrain RNG per course. Different Box2D builds may drift over long trajectories. Reference controllers use feedback rather than frame-perfect input tapes. Use the pinned Linux setup for comparisons.

## Standard evaluation

Each of the [9 exams](../../tasks/hillclimb/README.md) has a fixed terrain seed. Reach all five checkpoints by the final permitted decision for full credit. Each exam contributes 1/9 of the suite score. The standard agent timer starts when the session begins. The simulator also checks time from its first observation or action. Agent setup, image build and post-run verification are outside the agent budget.

Run `bash game_first_exam/tests/benchmarks/hillclimb/verify_harbor.command` with the project Harbor environment active and Docker running. This checks all 9 wins, a losing control and recordings without a model call.
