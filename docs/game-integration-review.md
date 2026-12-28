# Migration review

The base is a95d802. This update preserves the PR history and uses the upstream registry, client_exam contract and native Harbor 0.31.0. Checks concern the selected fixed game profiles.

All seven Tasks declare coding. Structured observations and discrete or JSON actions use GameClient. Observe is read-only. Steps advance the engine; the session deadline includes thinking and tools.

Overcooked runs native kitchens with joint control or a scripted partner. MicroRTS uses the Java grid engine, native WorkerRush/LightRush and WinLoss rewards. Football uses native Academy scenarios and actions. These are fixed challenges, without an RL training evaluation.

MicroRTS starts Xvfb before importing the JVM-backed library and releases the display on close. State setup and rendering stay in the sim.

Independent restricted Harbor runs passed Overcooked 2/2, MicroRTS 2/2 and Football 3/3 with complete score and audit coverage. Static checks passed 51 tasks; Harbor tests passed 57 cases. Native reference tests passed all three backends.

The source network setting is transformed by upstream run policy. Acceptance uses GAME_NETWORK=restricted, no extra hosts, a separate no-network verifier, sealed resource records, one CPU and one GiB for agent/sim, 256/128 PID limits and a 2 GiB agent storage budget. Monitor penalties use upstream defaults. No model evaluation was run.

The verifier validates trusted live records separately from the agent. It does not re-simulate the entire episode. Action traces, final records and movies stay outside the source repository.

Football runs headless during scoring. Its recorded frames are a diagram of the same native tracking state, not the native 3D camera. The coding agent receives structured state only. Overcooked and MicroRTS use their native visualizers for recording. This rendering difference does not alter their exposed observations, actions or score.
