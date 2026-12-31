# PuzzleJAX: Harbor standard integration

Pinned native MIT source: smearle/script-doctor at
7b46a9a6f5ce82b8e9b66f3bc722d247b37ce93e. The actual JAX PuzzleScript engine
owns rules, rewards, native forced restarts and wins. No replacement engine or
custom model gateway is used. See vendor/LICENSE and vendor/SOURCE.json.

## Frozen smoke coverage

Three seed-0 first levels: sokoban_basic, notsnake and sokoban_match3. Native
left/down/right/up/action are the five actions. Agent input is the official
visible ASCII formatter, legend and public RULES section. No hidden full-board
data, manual restart, undo or level navigation is added. step_env is called
directly, as in the official LLM loop, to preserve terminal wins rather than
Gymnax-style automatic reset. Native forced restart rules remain unchanged.
The original loop's 100-action cap is a common budget; agent wall time is 1200
seconds. This is a coding-agent migration, not the full upstream evaluation.

observe() caches formatter output without state/PRNG changes. PYTHONHASHSEED=0
and exact CPU requirements are required. Linux initial hashes were captured
independently and matched again inside Harbor, not copied from Windows.
Invalid actions are rejected before PRNG advancement.

## Scoring and recording

Primary score is binary native win. Heuristic delta plus native win bonus minus
native step cost remains a separate native return. The action cap without a
win is a valid failure. An isolated offline verifier grades trusted sealed
records; the agent accesses only the public client, not engine state or source.

Native RGB sprites are audit-only and do not augment agent observations.
Exact integer 2x nearest-neighbor replication supplies even H.264 dimensions;
game state and native pixels are unchanged. The six-frame-per-second replay is
action playback, not agent wall-clock time. Earlier odd-dimension recording
failures are preserved separately, never presented as completed videos.

## Validation on 2026-12-15

- Native Linux/Windows paired state, reward, termination, PRNG and read-only
  checks passed for all three games; native Sokoban victory takes 33 actions.
- All 47 frozen repository tasks, common regressions and native Harbor 0.23.0
  configuration tests passed. Native tests also cover invalid actions and wins.
- Actual Harbor simulation, collection, offline grading, resource artifacts and
  decoded videos passed for all three games. Only Sokoban has a winning oracle;
  the other two policies are explicitly partial ten-action calibrations.
- A separate 100-left-action Sokoban job is a valid budget-exhausted loss and
  preserves its native video.
- One native Harbor Codex/gpt-5.6-terra Sokoban smoke trial won in 33 actions,
  with no environment error. One seed is not a model ranking.

The validated execution variant reuses cached coding-agent/CPU bases with exact
canonical requirements and pinned files, the canonical monitor and independent
grader. It is not a fresh public-registry image validation. Resource enforcement
is report-only; no violation was observed. Remote API inference memory is not
part of container memory. Job records, videos and credentials stay outside Git.

## Native regression

The upstream parser writes caches, so the test entry copies source into an
owned temporary directory before testing a read-only repository bind:

```bash
docker build -f game_first_exam/tests/envs/puzzlejax.Dockerfile -t game-tests:puzzlejax .
docker run --rm -v "$PWD:/repo:ro" game-tests:puzzlejax bash game_first_exam/tests/run.sh puzzlejax
python ci_checks/check-games.py
python game_first_exam/tests/test_game_harbor.py
```

## Six-game repeated evaluation suite

`puzzlejax-six` freezes level 0 and seed 0 for Atlas Shrank, Lime Rick, Take Heart Lass, Zen Puzzle Garden, Not Snake and Multi-word Dictionary Game. Ten independent coding-agent trials per game are repetitions of that frozen level, not ten distinct levels. All six passed native paired transitions, rewards, termination, PRNG and read-only checks before packaging. The ten-action calibration policies are partial, not winning solutions. Native Harbor acceptance is separately required before model execution.

Atlas Shrank task revision 0.1.1 uses a 300-second client request timeout for first-action JAX compilation. Native actions, 100-action cap and 1200-second agent budget are unchanged. The original 30-second timeout calibration is retained separately.

## Atlas Shrank on Harbor 0.31.0

The simulator compiles one native transition with the frozen initial state
before serving requests. It discards that transition and preserves the
initial state and RNG. Both the agent entry and resource monitor wait for
the simulator health check. A server test measured 135.12 s of cold setup
and 0.05 s for the first accepted action, with the frozen initial fingerprint
and a valid independent verdict.
