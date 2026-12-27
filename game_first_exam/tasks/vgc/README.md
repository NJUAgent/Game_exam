# VGC doubles exams

The 18 standard tasks pair nine opponents with fixed and held-out team settings. The pinned poke-env fork and Pokémon Showdown run in the simulator. Team preview is automatic. Showdown randomness prevents bit-for-bit reproduction of battle outcomes.

| Opponent policies | Battles per episode | Primary metric | Success |
|---|---:|---|---|
| random, max_base_power, simple_heuristics, bc, llm | 1 | win (0 or 1) | Win the battle |
| sp, bcsp, sp16, bcsp16 | 5 | wins / 5 | At least 3 wins |

SP uses self-play. BCSP uses self-play initialized from behavior cloning. The 16 suffix identifies the 16-team checkpoint. The adapter starts the next battle automatically. All battles share the episode deadline. Unfinished battles contribute no wins. `games_played` counts completed battles, while the denominator stays fixed. `completion_score` equals 100 times the win fraction. Report the mean win fraction and the proportion of successful episodes separately.

The agent submits one legal index per active slot. Two submissions form one joint decision. Replacements can keep the current turn number. The outer step counter counts submissions. The battle state is in `obs["observation"]["observation"]`. The verifier checks series counters, score, success, native decisions and cumulative return against the sealed record. No training is performed.

**Offline availability.** Both `vs-llm` and `vs-llm-heldout` remain registered. Their opponent requires a remote API, so initialization fails explicitly in the offline simulator. No credentials are forwarded and no local opponent replaces them. Report the other 16 tasks as a subset.

The simulator installs [poke-env 0.15.0](https://github.com/cameronangliss/poke-env/tree/379a04628e42b2a2c94790c0788204b652f7ae1b) and [Pokémon Showdown](https://github.com/cameronangliss/pokemon-showdown/tree/913da3602a3aa1db79f9fdc5d5222eaf8d39569d) from checksum-pinned source archives. The frozen checkpoints and teams are part of the files image. Team preview is automatic. The player sees the serialized battle fields and legal actions. The video shows a text summary of the live battle.

For slot 0 we require at least one continuation. Slot 1 is filtered with native strict joint conversion. Submission repeats that check before changing the pending order. When Showdown requests only an opponent decision, the two exposed passes are placeholders. The native engine skips P1 order conversion in that case. Learned opponents keep the frozen policy and filter nonconvertible indices from its input mask, including spurious moves for an empty forced-switch slot. No random replacement is requested. Native `calc_reward` returns `None`, recorded as zero. Battle results come from Showdown. A completed native draw earns no win and the next battle proceeds if due.

## Harbor 0.31.0 and agent selection

All tasks declare `coding` through `metadata.agent_instructions.by_type` and use `client_exam.py` with `GameClient`. A program must parse a structured battle snapshot and choose a text index from a changing list for each slot. The direct text template expects a fixed enum and a different observation profile. These tasks have action-stepped time and no image input, canvas or viewer. No direct model or desktop interface is registered.

Use the default `restricted` launch. The public source template is rewritten by `game_network.stage` before trial execution. Setup and the separate verifier are offline. The agent reaches `sim` and at most the approved model host. The simulator has only an internal bridge. Both main and the resource monitor depend on the simulator's HTTP health check. The check uses `/status` so warm-up spends no game time.

Rank by descending mean primary score per family, then average families equally within one complete suite and observation mode. Equal scores tie. The report exposes a partial observed macro when families are missing. An incomplete run has no official macro score. Keep native returns and binary success rates separate.

See [validation and limitations](VALIDATION.md).
