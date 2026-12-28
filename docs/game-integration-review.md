# Migration review

The base is a95d802. This update preserves the PR history and uses the upstream registry, client_exam contract and native Harbor 0.31.0. Checks concern the selected fixed game profiles.

Only coding is routed for 36 frozen visual tasks. Current direct VLM routing expects a different profile. Frames are native 64 by 64 RGB. One accepted action advances one native step. The automatic-reset boundary retains the last pre-action frame. The Gym3 boundary does not distinguish death and engine timeout.

All 36 instances matched a separate native Gym3 environment for initial state, image, action effects, reward and serialized state over 45 steps or an earlier boundary. CoinRun passed 9 interface checks and 3 native tests. Static checks passed 80 tasks; Harbor tests passed 57.

Historical actions were replayed for all 36 tasks. Twenty-five successful sequences are provided as references. Eleven tasks retain oracle=none. Their existing sequences failed, which does not prove infeasibility. Procgen scores remain native returns with different scales and no cross-game normalization.

This CoinRun implementation supersedes standalone PR 1. Distinct seeds and easy/hard instances are retained.

The source network setting is transformed by upstream run policy. Acceptance uses GAME_NETWORK=restricted, no extra hosts, a separate no-network verifier, sealed resource records, one CPU and one GiB for agent/sim, 256/128 PID limits and a 2 GiB agent storage budget. Monitor penalties use upstream defaults. No model evaluation was run.

The verifier validates trusted live records separately from the agent. It does not re-simulate the entire episode. Action traces, final records and movies stay outside the source repository.
