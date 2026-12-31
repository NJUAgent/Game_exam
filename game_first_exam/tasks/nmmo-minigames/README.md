# Neural MMO 2.1 native minigames

This development suite freezes Team Battle, Protect the King, Race to the Center,
King of the Hill and Sandwich from official NeuralMMO/environment commit
`98b6bbdaa4aaa0c2b7d999738844807e7d73bd7c` (package 2.1.2).
The unchanged upstream archive and MIT license are bundled with the adapter;
installation verifies its SHA256. This is a Harbor coding-agent evaluation subset,
not the Meta MMO PPO training setup or an official leaderboard reproduction.

## Isolation and launch

Use `harbor run --game-suite nmmo-minigames --standard --list` for preflight.
Run with an existing native Harbor agent profile, or `configs/harbor/oracle.json`
for the waiting-policy integration baseline. No custom model gateway is used.
The simulator has its own Python 3.10 environment, pinned dependencies, files-only
images and per-episode map cache. The existing `nmmo` suite stays on 2.0.2 and the
card benchmarks retain their independent dependencies. No model calls, image
publication or deployments are performed by local regression tests.

## Frozen settings and native rules

Each family has seeds 44 and 45 (ten tasks). Base settings are 64 players,
eight teams of eight, NPC cap 64, full map size 112, base playable center 80,
and horizon/action budget 1024. One coding agent controls team 1 (players 1–8),
sharing their individual native observations and controller memory. In Race to
the Center it controls only player 1; the other 63 players use upstream Melee.
In team games 56 opponents use upstream Melee, except Sandwich uses unmodified
upstream Random (random walking). Upstream Melee tries to forage despite
Sandwich disabling resource observations and crashes because food_max is absent;
the engine and scripted sources are not patched to hide that incompatibility.
Upstream Meander is also incompatible with the native RNG (`choices` is absent).
The opponent policies are not
trained Meta MMO specialist/generalist policies and are not claimed to be strong.
Upstream team membership, spawning, friendly-fire and target semantics are retained.

| Game | Native class and initial difficulty |
|---|---|
| Team Battle | `TeamBattle`; native team survival task through tick 1024; last remaining team wins, and multiple surviving teams can win by completing the horizon task |
| Protect the King | `ProtectTheKing`; first member is leader; leader death culls the whole team; native ProtectLeader task and TeamBattle winner logic |
| Race to the Center | `RacetoCenter`; playable center 40; only terrain/resource systems; edge resurrection and 10-tick freeze; first completed center task wins; death fog disabled |
| King of the Hill | `KingoftheHill`; playable center 40; seize duration 10; terrain/combat/resource/communication; fog starts tick 32 at speed 1/16 with final size 5; native horizon and last-team-with-center rules |
| Sandwich | `Sandwich`; playable center 80; eight teams; inner NPC setting 2 per team, outer target 16 (actual spawn depends on map); minimum survival 500; fog starts tick 1 at speed 1/10, final size 5; native NPC orders/refill logic and +1 health increment |

Per-episode native game system toggles are authoritative: all systems exist in
the base configuration but the game can disable them. Adaptive training difficulty
is disabled so previous games cannot alter a frozen instance; each task resets once.
The smaller 64-player population and shared whole-team controller are explicit
evaluation choices. Base map size 112 accommodates the largest native center 80;
the smaller games center their native 40-tile playable region within that map.

## Interaction, scoring and termination

`step()` takes one JSON object mapping controlled alive player ID strings to
native action dictionaries. Omitted players wait. Each accepted call advances
the entire native world once; indices address each submitting player's own native
observation. Syntactic errors reject without mutation; native target/no-op semantics
are preserved. Only controlled living players' observations and task progress are
public. Full-world video is an audit visualization, never an image observation.

The primary score is binary membership of the native `game.winners` roster and
is aggregated with the existing versioned family-macro reducer. The native winning
score (including native speed/survivor bonuses) is retained separately. Per-tick
reward is the arithmetic mean of native rewards over the original controlled
roster (dead/missing members contribute zero), without reshaping native dynamics.
The episode ends on native game completion, elimination of the entire controlled
roster, or horizon. A racing death followed by native resurrection does not end
the controller episode. Horizon without a winner is truncation; a native win at
the horizon is game termination. Early agent exit retains an unfinished losing score.

The oracle is a waiting-policy smoke baseline, not an expert solution or a win
proof. Validation status is recorded below only after checks actually execute.

## Linux validation, 2026-12-04

Suite **0.1.2** and native-files image **0.1.2** passed all 75 task/suite/static
checks, 57 common tests, 17 Harbor 0.23.0 tests, seven new native-minigame tests,
seven existing 2.0 tests and 17 card-native tests (105 unit tests in total).
Native tests compare every frozen instance with a directly constructed official
environment, including observations, rewards, RNG state and the RNG's cached
direction index. They also check read-only queries, JSON wire serialization,
cross-team action rejection, racing resurrection, king-death team culling,
native team victory and independent sealed grading.

All ten frozen tasks completed through unmodified native Harbor Docker agents,
collection and separate no-network verifiers. Every trial has accepted actions,
a completed waiting-controller loop, valid evidence, zero simulator/infra errors,
complete provenance/runtime-image records and a fully FFmpeg-decoded live replay.
Three independent trials ran concurrently for this integration validation; the
public preparation default remains one concurrent trial. The original public
Dockerfiles and locally assembled pinned files-only images were used; no alternate
verifier provider or model gateway was introduced.

| Family | Seed 44 ticks | Seed 45 ticks | Waiting-policy wins |
|---|---:|---:|---:|
| Team Battle | 25 | 25 | 0/2 |
| Protect the King | 25 | 25 | 0/2 |
| Race to the Center | 24 | 23 | 0/2 |
| King of the Hill | 25 | 25 | 0/2 |
| Sandwich | 116 | 84 | 0/2 |

These are integration runs, **not new real-LLM evaluations**. In particular, the
waiting Sandwich team dies before its native 500-tick survival requirement.
The adapter retains native winner decisions; a completed run is not automatically
a successful game. Earlier development jobs with no accepted actions are retained
as failed client-readiness diagnostics and excluded from these ten runs. Version
0.1.2 converts Gymnasium's NumPy-valued action bounds to JSON-safe Python integers;
the engine is unchanged. No live source directory or native Harbor result was
overwritten during the final run.

The server's source snapshot is `/root/Game_exam_nmmo_minigames_v012_20261204`;
private evidence is outside the source tree under
`/root/game-exam-nmmo-minigames-validation-20261204/jobs/minigames-oracle-v012-20261204`.
No job logs, personal profiles or credentials are committed to this repository.

## Horizon reporting boundary

The pinned engine contains a horizon-task winner branch, but its winner update can precede completion of the horizon task at tick 1024. Merely reaching the horizon is not sufficient evidence of a registered winner. The adapter and independent grader retain the actual native winners roster; they do not add a tick 1025, award inferred survival wins or alter engine rules. The new 100-trial-per-game suite retains this boundary and keeps its results separate from earlier two-seed checks.
