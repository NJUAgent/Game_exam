# PTCG exams

Eight standard tasks use the pinned ptcg-engine. Three opponents choose a random, greedy or first legal action. Five LLM tasks select basic, reasoning, ReAct, Reflexion or ExpeL. Reflexion and ExpeL configure five unscored warm-up games. The five LLM variants share the `vs-llm` family. Use the task name to report each exam separately.

Each episode scores one match. A native Player 1 victory gives `win = 1` and `completion_score = 100`. All other valid outcomes score zero. The primary metric is `win`. Mean win over trials is distinct from the unweighted mean over families.

The seed selects two decks independently. The agent submits one legal action index per decision. The limit is 1000 agent decisions. The state is in `obs["observation"]["observation"]`. The public reward increment includes the agent action and any automatic replies up to the next decision. Reset and opening moves precede the first public action. The verifier checks that the sum of the increments equals the recorded native return.

The reference solution is a protocol smoke test. It does not establish a winning policy.

## Reference

- Engine source: `https://github.com/gemelom/ptcg-engine` (commit `92c3cc4fe85a26f102d7bb6b3e8be7678512d2e5`, version `0.1.0`).
- ReAct prompts and tool definitions (adapted): `https://github.com/zjunet/PTCG-Bench`.

## Remote opponents

These exams require restricted mode and a trusted host with HTTPS access to DeepSeek. Export a dedicated `GAME_OPPONENT_DEEPSEEK_KEY` in the launcher environment only. Never forward this variable through agent or task configuration. Build the pinned files images in the suite before running. Each trial may incur model charges.

Only the host calls `api.deepseek.com/chat/completions` with `deepseek-flash` (thinking disabled), over direct verified TLS without redirects. The host initiates a Docker exec pipe to the unprivileged opponent service. This service only accepts simulator decisions on the internal backend. It has no Docker socket, external route, published port or API key. The player cannot reach that network. The separate verifier has no opponent service or model dependency. Provider failures invalidate play. An invalid model choice may still use the harness's legal-action fallback.

All eight tasks declare coding. A program parses structured states and submits changing legal indices through GameClient. No image or desktop control is required. Reflexion and ExpeL each learn over five unscored seeded games against the basic harness. Reflexion retains lessons. ExpeL also retains heuristics. Only learned skills carry into the scored match. The memory layer uses a compact JSON reflection prompt, bounded history and at most 300 actions per warm-up. The service and monitor wait for warm-up. The separate verifier checks the sealed native outcome, action count and reward accounting without replaying inference.

See [remote trial results and Harbor validation](VALIDATION.md).

## Sealed evidence in suite 0.2.1

Build `episode-files` with the other pinned dependencies. After the agent stops and the simulator closes its recorder, the simulator hashes `final.json` and `episode.jsonl`. The offline verifier requires both files and the simulator manifest, checks the ordered requests, rewards and terminal event, then applies the native metric rules. A missing or inconsistent record invalidates the trial. This relies on trusted simulator storage and Harbor collection. It does not authenticate a compromised host. Prior runs without this seal cannot certify the new verification path.

## Ranking checks

Run `python game_first_exam/tests/check_suite_results.py ptcg` for the frozen-list fixtures. Pass a complete Harbor job directory as the second argument to check recorded scores. Rank higher primary scores first, with equal scores tied. Average tasks within each family, then weight families equally within a reporting group. A missing or invalid task prevents a complete ranking. These are single-controller exams. Fixed opponents are not leaderboard entrants.
