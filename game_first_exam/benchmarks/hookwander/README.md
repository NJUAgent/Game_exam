# Wander

[Original game](https://play.js13kgames.com/wander/) · [12 tasks and recordings](../../tasks/hookwander/README.md) · [Verification](VALIDATION.md)

Wander is a first-person grappling game released for js13kGames 2018.
One course connects eight crystals numbered 0 through 7. Traverse the
floating platforms by steering the camera, jumping and attaching the hook
to visible geometry. Falling returns you to the most recently contacted
crystal. The game controls momentum, gravity, collision, hook range and
charge, crystal activation and respawn.

## What runs

The Docker build downloads the original self-contained page. The image and
adapter verify SHA-256
`0798e8f4d409720ea514919c75f45e032d4f68e5f89f2d3e5cf41dcb47b7b79f`.
At runtime Chromium serves that page from the local copy and rejects other
requests. The simulator uses Playwright 1.55.0 and software WebGL. The
recording and GameClient both use the same 640 × 360 RGB view with the
native reticle and energy bar. The client receives no map, list of islands,
positions, velocities, hidden target IDs or internal camera angles.

The following changes make a fixed, action-stepped exam possible.

- Terrain generation receives seed 42 after the page initializes its sound
  buffers. Otherwise the device sample rate would change the random sequence.
  The browser audio output is muted.
- A headless browser acknowledges pointer capture. Each input dispatches
  one relative mouse event and the changed key presses or releases through
  the original page listeners. The original camera and ray cast decide the
  aim and the attachment point. The legacy island selection and absolute
  headings have been removed.
- Each command holds keys for 1–60 native ticks at 60 Hz. The adapter runs
  the original scene update and matrix updates for every tick. It renders
  at decision boundaries and advances the title animation by the same
  simulated time. The simulation waits between commands. Planning still
  consumes wall time. The recording shows one frame per decision plus the
  opening, so playback speed differs from game time.
- Later starts replay ordinary inputs from the original spawn before the
  trial. The starting position, momentum, orientation, charge and checkpoint
  all come from this run. The setup earns no score and consumes no controller
  actions. Only the simulator has the setup inputs. Each trial has a fresh
  browser context. There is no reset action.
- A private probe records the native checkpoint and respawn events. Ordered
  progress defines the exam score. Reaching the requested target is a
  `policy_stop`, since the native world can continue running.

## Interface

All tasks use the public coding entry. A controller decodes the PNG from
`observation["image_png_base64"]` and submits a string `dx dy keys frames`
through GameClient. Both mouse deltas must be integers from -2048 to 2048.
Positive x turns right, positive y looks down. Use an ordered subset of
`wasdjg` (W, A, S, D, Space, Left Shift), or `-` to release all keys.
The last field is the hold duration in ticks. For example, `0 -6 wg 12`
looks slightly up and holds forward and grapple for 0.2 seconds.

The current direct vision entry requires an enumerated action set. The
desktop entries require a real-time canvas. This contract pairs RGB with
relative numeric input and a paused clock, so it declares only `coding`.

## Scoring

The game has no normalized score for a segment. For a start at crystal S
and a target T, the exam counts the consecutive required contacts from
S + 1 through T. Divide the number credited by T − S. Earlier, repeated or
out-of-order contacts never add progress. Revisit a skipped crystal when
its turn comes. A fall or a budget stop keeps the fraction earned. The
native respawn location and the highest credited checkpoint may differ.
The full suite averages all twelve shares equally.

## Local setup

From the repository root, install the pinned requirements and Chromium
in the test environment. Set `HOOKWANDER_PATH` to a directory for the
release, then run the commands below. The Docker test image installs the
same dependencies and stores the page in `/opt/hookwander`.

```sh
python -m pip install -r game_first_exam/benchmarks/hookwander/requirements.txt
python -m playwright install --only-shell chromium
python game_first_exam/benchmarks/hookwander/runtime_files.py "$HOOKWANDER_PATH"
python game_first_exam/tests/test_hookwander.py
python game_first_exam/tests/benchmarks/hookwander/compare_native.py
```
