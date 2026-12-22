# VGC doubles exams

The 18 standard tasks pair nine opponents with fixed and held-out team settings. The pinned poke-env fork and Pokémon Showdown run in the simulator. Team preview is automatic. Showdown randomness prevents bit-for-bit reproduction of battle outcomes.

| Opponent policies | Battles per episode | Primary metric | Success |
|---|---:|---|---|
| random, max_base_power, simple_heuristics, bc, llm | 1 | win (0 or 1) | Win the battle |
| sp, bcsp, sp16, bcsp16 | 5 | wins / 5 | At least 3 wins |

SP uses self-play. BCSP uses self-play initialized from behavior cloning. The 16 suffix identifies the 16-team checkpoint. The adapter starts the next battle automatically. All battles share the episode deadline. Unfinished battles contribute no wins. `games_played` counts completed battles, while the denominator stays fixed. `completion_score` equals 100 times the win fraction. Report the mean win fraction and the proportion of successful episodes separately.

The agent submits one legal index per active slot. Two accepted submissions advance a native turn. The outer step counter counts submissions. The battle state is in `obs["observation"]["observation"]`. The verifier checks series counters, score, success, native turns and cumulative return against the sealed record. No training is performed.
