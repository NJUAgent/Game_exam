# LLM4CardGame: native multi-hand evaluation profiles

This suite runs the complete native games used by the paper's DouDizhu and UNO
branches, plus Leduc, Limit Hold’em, No-Limit Hold’em and Gin Rummy.
It contains seven scheduled matches: landlord versus two rule bots (500 hands),
both farmer seats versus a rule landlord (500 hands), UNO seat 0 versus a
random-legal opponent (500 hands), each of the three poker games (1,000 hands),
and Gin Rummy (100 hands). The four additional RLCard profiles control seat 0
against uniform-legal random opponents and retain mean native payoff, including
ties and negative deadwood penalties; their utility scales are never averaged. The two DouDizhu role win rates
are averaged with equal weight; UNO reports mean native RLCard reward (-1/+1).
There is no cross-game overall score. Match completion is separate from winning.

## Source and native behavior

LLM4CardGame reference: THUDM/LLM4CardGame commit
`34c278506b857466291bbd5bb31ca12e8cffd16d`, especially
`util/douzero_util/generate_eval_data.py`, `simulation.py`, `rlcard_agent.py`,
`util/rlcard_util/gen_data.py`, `eval_conf/game_info.conf` and the game prompts.
DouZero source is frozen at `718a5c920bf3361e34178a38f3b80458e176b351`.
Unmodified rule, move-generation and evaluation-policy files are bundled under
`vendor/`, with Apache-2.0 license and per-file SHA256 provenance. No torch,
pretrained neural policy, LLM gateway or training pipeline is used.

DouZero's GameEnv supplies legal combinations, turn order, card removal, bombs,
side wins, native utilities (landlord +/-2, farmers +/-1) and termination.
Deals use the official deck partition: landlord 20, up farmer 17, down farmer
17; the last three of the landlord's 20 are public bottom cards. There is no
bidding task. The unchanged native RLCardAgent rule policy runs in the trusted
sim; only its fallback RNG is supplied as a local seeded random.Random object.
It gets a copied acting-seat information set with all_handcards removed.

UNO uses unmodified RLCard 1.2.0. Native skip, reverse, wild and draw handling,
legal strings, winner and payoffs are preserved. Opponent actions are sampled
uniformly over legal IDs using an independent, trusted-side RNG. The canonical
single-hand RLCard adapter is copied into the runtime as single_hand.py from
the llm4cardgame-files image; running task containers never import host files.

## Observations, isolation and initialization

The service provides only the acting controlled seat's legal information.
For DouDizhu it whitelists player_position, player_hand_cards, other_hand_cards,
last_move, played_cards, num_cards_left_dict, bomb_num and card_play_action_seq.
The other-hand union does not identify which rival holds each card and is
inferable from the full deck, own hand and public played cards. all_handcards,
deck order, native objects, policy internals and RNG are never returned.
The other-hand union is globally sorted before serialization: native DouZero
concatenates seat-specific lists, whose boundaries and public sizes would
otherwise reveal individual rival hands. This filtering changes no game rule.

Formal tasks declare seed_policy=private-seed-v1, null initial_state_sha256 and
non-secret zero placeholders for seed/opponent_seed. Game.open independently
generates runtime seeds in the trusted sim. Per-hand seeds are derived with
SHA256. Actual seeds and the actual initial fingerprint are kept in trusted
final evidence, not in spec/observe/status, agent images or public task files.
This enables post-run reproduction by trusted evaluators without publishing a
reconstructible deal during play. frozen-v1 is restricted to explicit fixtures
and is not used by the evaluation suite.

The common service checks the adapter's current-state validate_action before
incrementing the step counter. An invalid action produces invalid_action without
advancing either game or RNG. A validator that mutates state is an environment
fault. No agent-controlled reset or seed setter exists. After a hand ends, the
service automatically starts the next scheduled hand; this is fixed task flow,
not permission to reset or discard an unfavorable hand.

## Execution and paper comparability

Harbor's native Codex agent writes a program that repeatedly uses GameClient.
The program can act autonomously across all 500 hands within one match. Native
games wait between requests. The fixed public budget is 250,000 controlled
decisions and 14,400 seconds per match; unfinished matches retain native results
but do not supply an official completed-match score.

For the farmer-side match, a single coding program handles alternating
seat-specific observations for both farmer seats and may share its memory.
After remembering both farmer hands, the controller can infer the landlord's
remaining cards by deck accounting. This is a centralized team-control profile,
not a single-seat hidden-information farmer evaluation; results must say so.
The original paper used separate prompt-based decisions, so this centralized
coding-controller condition is a recorded deviation. Likewise code execution,
private seeds, independent opponent RNG, program memory and wall-clock/action
budgets differ from the original direct-LLM harness. These results must be
labelled Harbor coding-agent results, not exact replicas of the paper leaderboard.
The native rules, opponents, role counts and metric definitions are preserved.

## Score and verifier

native_score is the win fraction for each DouDizhu side, and mean native reward
for UNO, only after the prescribed hand count is complete. An unfinished match
has a placeholder primary value 0; paper_scores remains unavailable for that
profile. Native utilities/returns and one record per completed hand are retained.
The versioned llm4cardgame_match reducer reports landlord win rate, farmer win
rate, their balanced mean, and UNO mean reward separately. It disables generic
cross-game means. Required 500-hand counts are checked before paper fields are
populated. The verifier checks each hand, its native payoff/score, counters,
completion flags, trusted seed record and task binding.

## Validation status

Native equivalence, leakage, invalid action, private-seed reproduction and match
aggregation tests are in test_llm4cardgame_match.py. On the Linux evaluation
host, all 57 frozen task checks and 87 common, card and Harbor 0.23.0 tests
passed on 2026-12-02. A separate 10-hand local-cache UNO fixture completed
the native Harbor collection and independent verification path with valid
results, enforced resource limits and no infrastructure or simulator errors.
This fixture is a plumbing check, not a model score. All three 500-hand model
tasks subsequently completed with native Harbor Codex and gpt-5.6-terra in the
local-cache execution variant described below. Independent verification and the
native job's derived report accepted all three matches, with resource enforcement
and no infrastructure, simulator or resource-limit errors. The temporary API
file was deleted and the job's containers were removed after completion. Native
records and performance reports are retained outside the public repository.
The public image configuration has not yet been exercised without that variant.
Use --game-suite llm4cardgame-paper for the 4,600-hand seven-profile configuration. Do not confuse
this profile with the earlier fixed-seed llm4cardgame smoke fixtures.

The evaluation host cannot reach Docker Hub. A separate, private execution
variant therefore uses its cached Debian bookworm Python 3.12.16 image instead
of the public Python 3.12.10 image. Only Node is copied from the host's existing
agent image; its project files are not reused. Codex stays at 0.167.1 and all
game packages, adapter files, rules, observations, limits and metrics stay pinned.
The monitor is built from this repository's same monitor source. Public frozen
task directories remain unchanged; prepared variant tasks have their own digests,
README notes and image ID provenance outside the repository. These runs must be
identified as the local-cache execution variant.

The local variant also sets both the verifier environment baseline and its
verification phase to no-network. An explicitly authorized temporary Docker
provider uses Harbor 0.23's bundled network_mode:none Compose overlay and checks
the live container's NetworkMode before allowing verification. Public agent
networking is unchanged. This avoids the unavailable auxiliary images needed
by Harbor's dynamic network-policy implementation; it does not enable verifier
internet access. The provider source hash and container checks are saved with
the private run's supplemental provenance. Public framework code is unchanged.

For automatic playback of a collected UNO model trial, run
`python scripts/uno_agent_demo.py <trial>/artifacts/data/episode.jsonl --config <job>/config.json`.
The player reads recorded public observations and actual submitted actions. It
does not generate replacement moves or display private initialization records.
The original Harbor config supplies the displayed model identity. Playback of
a partial trial is possible and does not imply the 500-hand evaluation completed.
Add `--video /path/outside-the-repository/uno-demo.mp4` to export an automatic
video and PNG preview. Video export uses the common Pillow, NumPy, imageio and
imageio-ffmpeg packages. The renderer visualizes recorded text observations;
it is not an image-observation evaluation and never generates substitute moves.

## Extension status and per-hand timing

Suite 2.0.0 adds the four RLCard matches with reducer 1.1.0. The earlier three
500-hand model results belong to their original frozen task digests and runtime;
they are not validation of the new suite, renderer or timing instrumentation.
Native tests now cover all seven match profiles, including a genuine opponent
fold before the controlled seat’s first turn. Such a hand is retained and scored:
the only available outer acknowledgement is `continue`. It consumes one client
decision and performs no native card action. No rejected deal is replaced.

Timestamped public observation events use trusted service monotonic seconds
since first interaction. Step events separately record adapter_step_seconds.
`scripts/card_match_timings.py <episode.jsonl> --output <external-directory>`
exports one CSV row per completed hand, with start/end, wall duration, adapter
time, client decisions, native moves and payoff. Wall durations include agent
computation, interaction waits, recording and handover; adapter time excludes
rendering and model/IPC waits. Initialization of the following hand is included
in the preceding boundary’s handover. The first observation is the zero-time
baseline. Incomplete hands are reported separately, never as completed samples.
Legacy traces have no per-hand timestamps and cannot produce a median or p95.

The game adapter now renders a 1920×1080 spectator table with locally drawn card art from only
whitelisted observations; its recorder saves this view during execution.
`scripts/card_agent_demo.py` can export actual model traces with recorded actions
and model identity into an external MP4. Cards, board, chips, results and private
card backs are visualizations of text observations, not upstream game GUI frames
or a change to the model’s input mode. No hidden hand or seed is read to render.

GuanDan and Riichi are separate pending native-engine integrations, not RLCard
substitutions. The THUDM repository contains GuanDan websocket clients but
references an external DanZero danserver and ai4 opponents. Riichi imports
util/mahjong_util/libriichi and loads mortal.pth; neither asset is included in
the repository at the frozen commit. User-supplied native asset locations are
awaited. No runnable tasks or purported model demos are published for those
two games until the native dependencies, legal observations, seeding, rewards
and termination have been checked. Riichi must record both whole-match and
individual-kyoku durations, rather than counting a multi-kyoku match as one hand.

The portable replay font is DejaVu Sans, with the upstream redistribution license
and URL/SHA256 provenance under the match adapter’s assets directory. No card
images or proprietary GUI assets are copied.

## Completed extension validation

On 2026-12-03 the Linux frozen source snapshot passed all 65 task static checks
and 90 common, native card and Harbor 0.23.0 tests. The four added native engines
completed separate offline full-count rollouts (1,000 poker hands each and 100
Gin Rummy hands) with valid native metrics. Each also completed a three-hand
Harbor Oracle collection/grading check and a separate three-hand native Codex
model demo with gpt-5.6-terra. All four model demos were independently accepted
with enforced resources and no infrastructure, simulator or resource-limit
errors. Their per-hand trusted timing CSVs and original records are kept outside
the public repository. These short model demos do not constitute full-count
model evaluation of the four new profiles. Temporary API files were deleted
and model-job containers were removed after completion.

The model demo tasks used the frozen 0.2.0 match-files payload and cached runtime.
Derived public-observation videos use the corrected renderer: 0.2.1 fixes native
Leduc’s scalar-string hand, and 0.2.2 labels Gin Rummy action IDs as actual draws,
discards, knocks and scoring, and displays both other DouDizhu seats with public
card counts. Source rules, model observations, native records and scores from
those demo runs are retained as originally executed. The public suite 2.0.2
pins the corrected renderer for subsequent live recordings; the video exporter
also records actual action labels and supports this spectator view.
