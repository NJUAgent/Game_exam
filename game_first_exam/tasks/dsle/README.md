# DSLE native integration

The `dsle` suite freezes the phase-1 DSLE exam set: three Asylum Demon encounters
on the native DSLE engine ([ConnAALL/dsle](https://github.com/ConnAALL/dsle) v0.1.0,
unmodified) — a 25% boss-damage-with-survival exam and a defeat exam on the boosted
scenario save, plus a defeat exam on the standard save. DSLE is the official
paper-backed benchmark ([arXiv:2608.09902](https://arxiv.org/abs/2608.09902),
AAAI AIIDE 2026); the exam tasks are this repository's own standard-mode freezing
of its Gymnasium interface. Taurus Demon and Ornstein & Smough exams are planned
for a later phase and are not frozen yet.

## Native settings and mode differences

- Boss, scenario save (standard/boosted), observation mode, action cadence
  (250 ms per action) and native action limit are frozen per instance; the
  adapter is the unmodified Gymnasium client (`dsle.make`).
- The native Discrete(14) action space is exposed as a 14-name enum.
- Observation profile `image-v1`: the native grayscale 800x600 game frame as
  PNG; no diagnostic fields are forwarded to the agent.
- Native truncation: the fight's action budget (`max_steps`) ends the episode.
  Victory requires the native defeated flag; HP zero alone is not a kill.
- The engine is a live game, not a simulator: it runs in real time and cannot
  be seeded, so `initial_state_sha256` is a calibration placeholder (below).
- Agent egress is the repository allowlist (model APIs and package registries only,
  `scripts/set_agent_egress.py`), not open internet: GitHub, Hugging Face and the
  general web stay closed during the exam.

## Exam matrix

| Task | Family | Boss / save | Objective | Game budget |
|---|---|---|---|---|
| dsle-asylum-25pct-i01-standard | asylum-25pct | Asylum Demon / boosted | ≥ 25% boss damage and survive | 480 actions (120 s) |
| dsle-asylum-kill-i01-standard | asylum-kill | Asylum Demon / boosted | defeat | 1200 actions (300 s) |
| dsle-asylum-stock-i01-standard | asylum-stock | Asylum Demon / standard | defeat | 1200 actions (300 s) |

## Deployment

The sim container carries only the pinned DSLE Gymnasium client. The game runs in
the upstream `dsle-runtime` container on the evaluation host: Linux x86-64, an
NVIDIA GPU with Vulkan, and the user's own Dark Souls: Remastered files
(bind-mounted read-only, never redistributed). The sim reaches that deployment
through the `external` runtime's authenticated Unix socket, mounted from the
runner-named directory `RCB_DSLE_RUN` at `/run/dsle` (see the task compose
files). The `local` runtime inside the sim container would need GPU and ptrace
privileges the standard trust boundary does not grant.

## Calibration TODO (required before real evaluation)

- `initial_state_sha256` in each instance is a deterministic placeholder: the
  service fails closed (an environment fault) until each task is recalibrated
  against a live deployment (`adapter.fingerprint()` hashes the live HP,
  location and step state at the fight-ready reset point).
- Action/time budgets and the 25% damage threshold follow the exam design
  document and have not been measured on real hardware yet. The native game AI
  and animation randomness cannot be seeded; the design document recommends
  multiple independent evaluation instances (one attempt each) per exam.
- DSLE is GPL-3.0-only; this repository only imports the client, no upstream
  code is redistributed.

## Coding-agent interface audit

| Boundary | Native behavior / public evaluation behavior |
|---|---|
| Environment | dsle v0.1.0 Gymnasium client; game engine unmodified |
| Initialization | Frozen boss, save, cadence, budget are evaluation conditions |
| Observation | Native grayscale frame as PNG only (`image-v1`) |
| Action | 14-name enum over the native Discrete(14) |
| Feedback | observe/step return observation, step, done, steps_remaining, time_left_s |
| Score | completion_score 100/0; kill families require the native defeated flag, the damage exam also requires survival |
| Ending | Native boss defeat / player death / native max_steps; wall-clock seals the episode |
