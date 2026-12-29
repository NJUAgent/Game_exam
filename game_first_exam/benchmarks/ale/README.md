# Arcade Learning Environment

The `ale` suite groups three independently registered Atari benchmarks.
[Breakout](../breakout/README.md), [Q*bert](../qbert/README.md) and
[Seaquest](../seaquest/README.md) each have three frozen tasks. Suite version
0.8.0 evaluates every task in one **20-minute authoring session with up to
three isolated attempts**.

```bash
harbor run --game-suite ale --standard --list
harbor run --game-suite ale --standard -c configs/harbor/oracle.json \
  --plugin game_harbor:GameRecords \
  --job-name ale-oracle -y
```

For model calibration, substitute `configs/harbor/codex-deepseek-high.json`
and select a fresh job name. Use Harbor 0.31.0 and restricted GameDocker.
As in the other Game Exam tasks, staging replaces the source network declaration
with offline setup and an agent grant to `sim` plus at most one approved model
endpoint. Public staging is rejected for this controller protocol. The separate
verifier runs offline.

## Session and scoring

The author submits a self-contained Python file with
`python /app/submit.py controller.py`. Each accepted submission runs a
read-only snapshot in its own one-use container. The command returns the
score and the last 4 KiB of the controller log
once the attempt is over. The author can revise the next submission.
Authoring, revisions, runner time and waiting share the 20-minute budget.
Use `--game-suite breakout`, `qbert`, `seaquest` or a local task path for a
subset. No host submission plugin or host bind mount is needed. The task's
`agent-phase` clock starts when Harbor enables the agent's access to `sim`.
The simulator uses one monotonic deadline, including initialization of each
episode. A cutoff during initialization seals a zero-step attempt. Closing the
agent phase also seals the session, even if no program was submitted.

All three workers and the simulator are prebuilt and audited as Compose
services in the trial. Only `sim` spans the author and private backend bridges.
Before submissions, `sim` accepts one outbound control connection from each
worker, identified by its Compose address. The game endpoint admits only the
active worker; the submission endpoint excludes all workers. Workers mount no
game evidence or agent files. Each runs as UID 65534 with no capabilities, a
read-only root, 64 MiB `/tmp`, 64 PIDs, one CPU and 1 GiB RAM. The worker seals
the source in a Linux memfd and stops descendants before returning. The Game
Exam monitor observes these services; the kernel enforces worker limits.

The verifier checks the frozen instance and score for each recorded attempt
and takes the highest verified normalized score. The artifacts contain
`data/best-of-three.json` and `data/attempts/attempt-1/` through
`data/attempts/attempt-3/` for the submissions actually made. Each contains
the controller snapshot, simulator trace, replay and provisional result.
The offline verifier recomputes every score from the trusted final state,
checks the manifest, controller hashes, attempt directories and winning final,
and breaks ties by submission order. No submission is a valid zero. Genuine
infrastructure or inconsistent evidence invalidates the session. The trial
`data/final.json` is the winning final (or a zero-submission record).
Earlier single-episode and 0–1 results belong to their original versions.

## Native engine and evaluation

The simulators install the official `ale-py==0.12.1` wheel and bundled ROMs
with Gymnasium 1.2.3. ALE v0.12.1 comes from commit
[`8a8fafb1ac37796e3e8197a2e5727204fa1b926d`](https://github.com/Farama-Foundation/Arcade-Learning-Environment/tree/v0.12.1)
under [GPL-2.0](https://github.com/Farama-Foundation/Arcade-Learning-Environment/blob/v0.12.1/LICENSE.md).
Cartridge rights remain with their original owners. The repo stores the adapter
and dependency pins. The agent receives a client and NumPy/Pillow for image processing.

The adapter forwards one native minimal-set action per call. It keeps ALE v5's
four-frame action repeat, 25% sticky actions, 108,000-frame native truncation
and native rewards and termination. Each attempt has a 3,000-action cap and
one seeded episode with no in-episode resets.
The service sends one 160×210 RGB PNG per observation alongside remaining lives,
the last reward increment and cumulative return. Suite 0.6.0 introduces selected
mid-game starts. Before serving an observation, the isolated simulator replays the
fixed native input sequence in the instance. This reproduces the opening state and
sticky inputs through ALE itself. The warm-up earns no task points and consumes no
agent actions. The first public observation has step and return zero.

The verifier retains `native_return`, `lives`, `target_fraction` (return divided
by the task target, clipped to [0, 1]) and Seaquest's `refill_completed`.
The primary score is `normalized_score = 100 * target_fraction`. The two low-oxygen Seaquest tasks start
counting toward the normalized score once the player completes a full refill
before their first loss. The agent can finish after meeting the target and any
refill requirement. ALE's native termination is independent of these goals.
The original ALE RL protocol evaluates trained policies by cumulative return
across episodes. Report the complete `family_macro` within each game separately;
this fixed-start best-of-three evaluation is not an official ALE leaderboard.

Opening positions, remaining lives and native game progression distinguish the
challenges. A single model run per task measures observed performance. Ranking
the challenges by empirical difficulty would require repeated comparable runs.

Each isolated simulator writes `episode.jsonl`, `final.json` and `replay.mp4`.
The replay records the initial image and one image per action at six playback frames per second.
