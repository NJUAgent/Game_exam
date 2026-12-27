# Hill Climb Racing Env

[Alex Zheng's GPL-3.0 Gymnasium environment](https://github.com/alexzh3/hillclimbracing/tree/a696c230e6cc68c34803768b10c18e78ccbdb66a)
supplies the driver, car, terrain generation, contacts, termination and per-frame distance reward. The source archive is checked before installation. The simulator runs offline after build. This benchmark evaluates that open-source environment, independently of the commercial mobile game.

## Controls and scoring

All nine tasks use the `coding` entry. A program reads numeric observations through the shared `GameClient` and adjusts the pedal in a feedback loop. The client receives no screen image. Video is collected for review.

The adapter instantiates `hill_racing_env.envs.hill_racing.HillRacingEnv` with its default three discrete pedals, distance rewards and terrain generator. The engine advances at 60 Hz. To bound HTTP traffic each decision repeats one pedal for six native ticks, so the controller can switch pedals at most ten times per simulated second. The simulation pauses between decisions. Native death and the native stuck timer end a hold immediately. The exam uses shorter courses (25–500 m) to measure progress across terrain and time budgets. Crossing each course's finish alive ends the run with `policy_stop`, distinct from the native 1,000 m finish.

Rewards sum the native rewards within each hold. The primary metric is the fraction of five distance checkpoints reached, with the finish checkpoint requiring a living driver. The score uses the engine's maximum whole-metre distance since spawn, so reversing and driving back cannot earn the same checkpoint twice. All nine courses contribute equally.

Besides the Gymnasium observation, the client gets body velocity, pitch and pitch rate, a short local road profile, the odometer, tick count and finish distance. The additional telemetry lets a controller anticipate terrain without a rendered view. Replays draw the original ground, car and driver on a headless Pygame surface at half resolution. The live recorder saves the opening state and one frame after each hold, encoded at 6 fps. The renderer has its own scaled geometry cache. No driver model or game source is copied into the agent workspace.

## Reproducibility

The Linux builds compile `noise==1.2.2` with floating-point contraction disabled. This preserves the same terrain sample rounding on arm64 and amd64, including the point at x = 23 m for saddle (seed 3). Startup checks the full initial observation hash without rounding or a tolerance. Different Box2D builds may drift over long trajectories. Reference controllers use feedback rather than frame-perfect input tapes. Compare trajectories on the same architecture.

In the test image, run `python game_first_exam/tests/test_hillclimb.py` from a mounted checkout. The test replays all nine reference runs and a coasting control in a separate upstream environment with the same seeds and actions. It checks every HTTP observation, reward sum, termination flag, checkpoint score, log and video frame count.

## Standard evaluation

Each of the [9 exams](../../tasks/hillclimb/README.md) has a fixed terrain seed. Reach all five checkpoints by the final permitted decision for full credit. Each exam contributes 1/9 of the suite score. The time limit starts when the agent session begins. The simulator also checks time from its first observation or action. Agent setup, image build and post-run verification are outside the agent budget.

Run `bash game_first_exam/tests/benchmarks/hillclimb/verify_harbor.command` with the project Harbor environment active and Docker running. This checks all 9 wins, a losing control and recordings without a model call.
