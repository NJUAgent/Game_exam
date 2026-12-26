# POGEMA

[Deployment, frozen maps and checks](../../../docs/POGEMA_PRACTICE.md)

## Native engine

The vendored [POGEMA source](https://github.com/Cognitive-AI-Systems/pogema/tree/91bbceea20ab5e7fbb44727abb00209bbc759147) reports version `2.0.0a` and is pinned by `vendor/SOURCE.json`. The adapter calls `pogema_v0(GridConfig(size=..., num_agents=..., seed=...))`. The upstream engine owns generation, local observations, simultaneous action selection, fixed-order collision resolution, arrival, removal and the 64-step horizon. It supplies per-role rewards and terminal metrics. There is no separate physics model or real-time tick rate.

Each active role gets its own native 3×11×11 tensor as nested lists. Channels encode obstacles, occupancy and that role's clipped target. A shared source runs in separate Monty interpreter processes with private memory. Each policy returns 0–4 for wait, up, down, left and right. No role can inspect the controller process, send messages or query other views. The adapter renders a top-down audit video from the trusted grid. Video frames, internal coordinates and targets are excluded from the client.

## Exam contract

All three tasks use Harbor standard mode and declare only `coding`. They require a Python class, persistent per-role state and a source upload. The public client exposes progress or practice summaries. It offers neither a direct per-role action loop for a language model nor an image stream or interactive desktop for visual agents. The 4-role fixture also requires Python even though its outer action is an enum.

- The 4-role regression uses one 8×8 game. `/policy` locks the first accepted upload. `GameClient.step("advance", ...)` runs one joint move through the common server. Early termination preserves completed steps. The policy server specializes upload and failed-policy handling, including retries of an already completed request.
- The 16- and 32-role tasks each use a 16×16 grid. The agent has 600 wall-clock seconds for coding, unlimited practice on indices 0–63, and registering a candidate. A practice game advances automatically. The last accepted candidate freezes on finish or session end. The trusted simulator resets role state and runs ten hidden games, with no further agent interaction.

The host contract delegates instance and layout checks to `benchmark_tools.client_exam`. It describes the different public action method and timing for registration. The task-specific service adds the candidate lifecycle and private evaluation because a final output file alone cannot distinguish the last accepted registration from a later edit. Shared GameClient transport, collection hooks, restricted network, monitoring, grading and reporting remain in use.

## Score

A role earns one arrival on first reaching its goal, including on step 64. Each valid game has ISR = arrivals / roles and CSR = 1 if all arrived, else 0. The batch uses the mean of each metric. A missing policy or a policy failure earns zero for the affected formal games. A simulator or collection failure cannot supply a valid model result. The independent verifier checks the frozen ordered map commitment, arrival ledger, policy identity and native metrics.

Rank complete `pogema` runs by descending family-macro ISR, equally weighting the two sizes. The score is already in [0, 1]. Equal scores remain tied. CSR and steps are diagnostics. The shared `all_arrived` success flag requires all roles in every scored game. Roles cooperate within a task and have no separate leaderboard. Use `pogema-regression` for the 4-role fixture. The repository's `--all` discovery includes this fixture, so its aggregate is unsuitable for the two-task ranking.
