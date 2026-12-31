# VGC doubles exams

The 18 standard tasks pair nine opponents with fixed and held-out team settings. The pinned poke-env fork and Pokémon Showdown run in the simulator. The player selects two leads and two reserves in each battle. Showdown randomness prevents bit-for-bit reproduction of battle outcomes.

| Opponent policies | Battles per episode | Primary metric | Success |
|---|---:|---|---|
| random, max_base_power, simple_heuristics, bc, llm | 1 | win (0 or 1) | Win the battle |
| sp, bcsp, sp16, bcsp16 | 5 | wins / 5 | At least 3 wins |

SP and BCSP are local checkpoint labels. The suffix distinguishes the two files in each pair. The adapter starts the next battle automatically. All battles share the episode deadline. Unfinished battles contribute no wins. `games_played` counts completed battles, while the denominator stays fixed. `completion_score` equals 100 times the win fraction. Report the mean win fraction and the proportion of successful episodes separately.

The agent submits one legal index per slot, starting with four distinct team indices. Two submissions form one joint decision. Replacements can keep the current turn number. The outer step counter counts submissions. The battle state is in `obs["observation"]["observation"]`. The verifier recounts wins from sealed per-battle outcomes. It checks four distinct draft slots, at least two paired decisions per completed battle, increasing end steps, the win fraction, success and zero native return. The observation profile is `state-json-v2`. No training is performed.


The simulator installs [poke-env 0.15.0](https://github.com/cameronangliss/poke-env/tree/379a04628e42b2a2c94790c0788204b652f7ae1b) and [Pokémon Showdown](https://github.com/cameronangliss/pokemon-showdown/tree/913da3602a3aa1db79f9fdc5d5222eaf8d39569d) from checksum-pinned source archives. The frozen checkpoints and teams are part of the files image. The player sees the serialized battle fields and legal actions. The video shows a text summary of the live battle.

For slot 0 we require at least one continuation. Slot 1 is filtered with native strict joint conversion. Submission repeats that check before changing the pending order. When Showdown requests only an opponent decision, the two exposed passes are placeholders. The native engine skips P1 order conversion in that case. Learned opponents keep the frozen policy and filter nonconvertible indices from its input mask, including spurious moves for an empty forced-switch slot. No random replacement is requested. Native `calc_reward` returns `None`, recorded as zero. Battle results come from Showdown. A completed native draw earns no win and the next battle proceeds if due.

## Team preview and public information

Suite 0.5.5 uses `choose_on_teampreview` in the pinned doubles environment.
Reset waits for the native decision queues. The first decision is team preview.
Waiting for turn one here would prevent the player from picking a team.
The native wrapper obtains the opponent draft independently. Learned opponents use
their own policy, while the built-in players retain their native random preview.
For fixed matchups the native environment's second client receives `team2`
explicitly. The wrapper uses the opponent object to choose orders only.
A builder passes through the native packed team unchanged. This lets Showdown
populate form details during preview instead of preloading empty ones, which
duplicated Rotom-Heat and Tauros-Paldea-Aqua. Both sides must have six distinct
base species. No entry is discarded to fit the policy. Both preview pairs count toward decision and submission totals. No score is earned
until Showdown reports a win. Neither the opponent draft nor its private PP, stats
or team order is exposed. The player gets the open sheet, known field effects,
boosts, status and effect counters, side conditions, own PP and slot flags from P1.
Start turns and layer counts preserve native semantics without inferring hidden
durations. V1 and V2 results must be reported separately.

## Reference player

The partial Oracle selects four distinct entries in native order and reads
the legal list again after every submission. It prioritizes moves aimed at a
live opposing slot, then untargeted moves, switches or passes, then own-side
targets. Ties on the opposing side favor the lower visible HP fraction.
This is a heuristic. The engine still allows deliberate ally targeting, and
spread moves can hit allies. The Oracle has no extra submission cap or
access to private battle objects. Its outcomes are smoke tests only.

## Repeated evaluation

The 1/5-battle suite is a smoke check. A win on it is weak evidence of playing
strength. For a balanced local comparison run `python scripts/vgc_repeated.py [--offline] <job>/game-report/summary.json ...` with complete restricted reports.
Include all 18 tasks, or exactly the 16 non-LLM tasks with `--offline`. Use the
same model, agent settings and prompt. Schedule at least 20 battles per task and
the same total per task, for example 20 single episodes and four five-game
episodes for their respective tasks. Collect these as separate Harbor jobs.
The helper checks the source exam lock, rejects duplicate trial IDs, incompatible
conditions and missing results, verifies each episode score and reports scheduled
and completed games, wins, win rate, across-episode sample SD and a 95% Wilson
interval per task. Unfinished scheduled games retain zero credit. The `macro_by_format` table gives each family one vote within its team distribution and series length. Never mix the two scopes. The interval
is descriptive under a binomial approximation. Within-series correlation and a
fixed team pool limit interpretation. This is a local comparison protocol, not
a replication of upstream training seeds or its published evaluation.

## Source and differences

The [upstream tree](https://github.com/cameronangliss/vgc-bench/tree/d79f9532947ac114dce1dda2456a590afcd375b2) pins the same Showdown submodule. All 1,496 team files match after line-ending normalization. The three lookup tables, team builder and policy network also match. The local utilities resolve tables relative to the package. The policy encoder is byte-identical to the pinned upstream source. It no longer silently discards entries after slot six. All five checkpoint metadata records enable team preview and expect 6,936 features plus a 214-element action mask.

The BC weights match [upstream seed 1, epoch 100](https://huggingface.co/cameronangliss/vgc-bench-models/blob/204c76741829ca0681629e41382043c385850d5c/results/saves_bc/seed1/100.zip) by SHA-256. The other four archives came from [the local integration commit](https://github.com/NJUAgent/Game_exam/commit/7be63f9ccf2fd335871f2a27d83139e7fec02533). Their SHA-256 values have no match in that model repository at the cited revision. Use them only as fixed local opponents. Do not attribute their scores to the paper models.

### AutoDL training evidence

The trainer identified AutoDL as the training platform. Each original download
matched the corresponding local ZIP byte for byte. Both the Jupyter file and
referrer paths in Windows download metadata identified the save directory.
The [source manifest](../../benchmarks/vgc/SOURCE.json) includes the relative
paths, archive and policy digests, saved PPO settings and update counters.

| Local opponent | Download path relative to vgc-bench/results | Run label |
|---|---|---:|
| bcsp | saves_bc_sp/reg_all/2_teams/seed1/301056.zip | 1 |
| sp | saves_sp/reg_all/2_teams/seed2/301056.zip | 2 |
| bcsp16 | saves_bc_sp/reg_all/16_teams/seed2/1001472.zip | 2 |
| sp16 | saves_sp/reg_all/16_teams/seed1/1001472.zip | 1 |

The [reference trainer](https://github.com/cameronangliss/vgc-bench/blob/d79f9532947ac114dce1dda2456a590afcd375b2/vgc_bench/train.py#L117-L134)
uses the same run ID for its seed directory and [global seeding](https://github.com/cameronangliss/vgc-bench/blob/d79f9532947ac114dce1dda2456a590afcd375b2/vgc_bench/train.py#L276).
The SB3 seed stored inside each archive is null. The training directory is
gone. The run labels support a conditional reconstruction of global seeds
and team IDs with the pinned [team builder](https://github.com/cameronangliss/vgc-bench/blob/d79f9532947ac114dce1dda2456a590afcd375b2/vgc_bench/src/teams.py).
The actual training code, command, teams, seeds and BC initialization remain
unconfirmed. Held-out describes the exam sampling rule only.

Run python game_first_exam/tests/test_vgc_scoring.py from the repository
root to check the archived parameters, path conventions and reconstructed
team hashes. The test works without access to the private download metadata.

The [mirror test](../../tests/native_vgc_mirror.cjs) is loaded only in test runs. Start the pinned Showdown worker with `NODE_OPTIONS=--require=/audit/compare.cjs` after mounting that file at the specified path. Each completed match must emit one `VGC_MIRROR_OK` and no `VGC_MIRROR_FAILURE`. It captures the actual server seed on battle construction and feeds the same team and order messages to a second native BattleStream. It compares battle events excluding clock stamps, turn, PRNG state, ending and winner after each input. The Python test checks the public state, submission grouping, wrapper rewards and native termination. No server seed or second battle is exposed to the player.

## Harbor 0.31.0 and agent selection

All tasks declare `coding` through `metadata.agent_instructions.by_type` and use `client_exam.py` with `GameClient`. A program must parse a structured battle snapshot and choose a text index from a changing list for each slot. The direct text template expects a fixed enum and a different observation profile. These tasks have action-stepped time and no image input, canvas or viewer. No direct model or desktop interface is registered.

Use the default `restricted` launch. The launcher applies the restricted policy to staging copies and rejects public mode for remote tasks. Setup and the separate verifier are offline. The agent reaches `sim` and at most the approved model host. The simulator has only internal bridges. Both main and the resource monitor depend on the simulator's HTTP health check. The check uses `/status` so warm-up spends no game time.

Rank by descending mean primary score per family, then average families equally within one complete format and observation mode. Equal scores tie. The report exposes a partial observed macro when families are missing. Each planned task contributes one valid result. The report rejects duplicate attempts for the same task. A selected subset can be complete for its own report, so compare the selected task list with the frozen suite before publishing a full-suite score. Never count missing infrastructure results as losses. Keep native returns and binary success rates separate.

The shared `Game` service validates the public grammar before it counts a submission. An optional read-only `is_legal_action` check handles state-dependent constraints. A rejected action leaves the observation and step intact. A simulator exception invalidates the trial. The monitor starts after the simulator becomes healthy. The service timer starts on first observation or accepted action. The client caps its displayed time by the remaining session budget.

See [validation records](VALIDATION.md).

## Remote opponents

These exams require restricted mode and a trusted host with HTTPS access to DeepSeek. Export a dedicated `GAME_OPPONENT_DEEPSEEK_KEY` in the launcher environment only. Never forward this variable through agent or task configuration. Build the pinned files images in the suite before running. Each trial may incur model charges.

Only the host calls `api.deepseek.com/chat/completions` with `deepseek-flash` (thinking disabled), over direct verified TLS without redirects. The host initiates a Docker exec pipe to the unprivileged opponent service. This service only accepts simulator decisions on the internal backend. It has no Docker socket, external route, published port or API key. The player cannot reach that network. The separate verifier has no opponent service or model dependency. Provider failures invalidate play. An invalid model choice may still use the harness's legal-action fallback.

The original local Llama player is replaced with remote inference. The Showdown fork checks both slots jointly before submission, including forced switches and missing active slots. The host opponent now chooses four team members. These calls use the existing restricted service and share the episode budget. The wrapper requires four digits without commas.

## Sealed evidence in suite 0.5.3

Build `episode-files` with the other pinned dependencies. After the agent stops and the simulator closes its recorder, the simulator hashes `final.json` and `episode.jsonl`. The offline verifier requires both files and the simulator manifest, checks the ordered requests, rewards and terminal event, then applies the native metric rules. A missing or inconsistent record invalidates the trial. This relies on trusted simulator storage and Harbor collection. It does not authenticate a compromised host. Prior runs without this seal cannot certify the new verification path.

## Ranking checks

Run `python game_first_exam/tests/check_suite_results.py vgc` for the frozen-list fixtures. Pass a complete Harbor job directory as the second argument to check recorded scores. Rank higher primary scores first, with equal scores tied. Average tasks within each family, then weight families equally within a reporting group. Separate standings by `team_source` and `games_per_episode`. A missing or invalid task prevents a complete ranking. These are single-controller exams. Fixed opponents are not leaderboard entrants.
