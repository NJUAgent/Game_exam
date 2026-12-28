# Migration review

The base is a95d802. This update preserves the PR history and uses the upstream registry, client_exam contract and native Harbor 0.31.0. Checks concern the selected fixed game profiles.

This PR contains no frozen Task or suite. Agent types apply to individual Tasks, so none is asserted here. The adapter is registered for future tasks.

Native test container builds passed 9 interface checks and 3 real-engine comparisons. Static checks passed for 44 existing tasks; Harbor tests passed 57 cases. There is no new Harbor game episode to certify.

The source network setting is transformed by upstream run policy. Acceptance uses GAME_NETWORK=restricted, no extra hosts, a separate no-network verifier, sealed resource records, one CPU and one GiB for agent/sim, 256/128 PID limits and a 2 GiB agent storage budget. Monitor penalties use upstream defaults. No model evaluation was run.

The verifier validates trusted live records separately from the agent. It does not re-simulate the entire episode. Action traces, final records and movies stay outside the source repository.
