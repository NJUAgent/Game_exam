# PTCG exams

Eight standard tasks use the pinned ptcg-engine. Three opponents choose a random, greedy or first legal action. Five LLM tasks select basic, reasoning, ReAct, Reflexion or ExpeL. Reflexion and ExpeL configure five unscored warm-up games. The five LLM variants share the `vs-llm` family. Use the task name to report each exam separately.

Each episode scores one match. A native Player 1 victory gives `win = 1` and `completion_score = 100`. All other valid outcomes score zero. The primary metric is `win`. Mean win over trials is distinct from the unweighted mean over families.

The seed selects two decks independently. The agent submits one legal action index per decision. The limit is 1000 agent decisions. The state is in `obs["observation"]["observation"]`. The public reward increment includes the agent action and any automatic replies up to the next decision. Reset and opening moves precede the first public action. The verifier checks that the sum of the increments equals the recorded native return.

The reference solution is a protocol smoke test. It does not establish a winning policy.

## Reference

- Engine source: `https://github.com/gemelom/ptcg-engine` (commit `92c3cc4fe85a26f102d7bb6b3e8be7678512d2e5`, version `0.1.0`).
- Benchmark wrapper (not migrated): `https://github.com/zjunet/PTCG-Bench`.
