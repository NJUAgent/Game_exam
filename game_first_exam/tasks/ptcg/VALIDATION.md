# PTCG integration check

## Remote opponent validation

The reference programs played against real DeepSeek Flash opponents. These single trials check the protocol and grading. They cannot estimate win rates. Calls include all inference during warm-up.

| Task | Seed | API replies | Public steps | MP4 frames | Native return | Win |
|---|---:|---:|---:|---:|---:|---:|
| ptcg-vs-llm-i01-standard | 3 | 50 | 118 | 119 | 0.73 | 0 |
| ptcg-vs-llm-reasoning-i01-standard | 4 | 11 | 17 | 18 | 0.18 | 0 |
| ptcg-vs-llm-react-i01-standard | 7 | 93 | 97 | 98 | 1.105 | 0 |
| ptcg-vs-llm-reflexion-i01-standard | 8 | 400 | 23 | 24 | 0.83 | 0 |
| ptcg-vs-llm-expel-i01-standard | 9 | 715 | 99 | 100 | 2.57 | 0 |

The run used Harbor 0.31.0 task staging in restricted mode, then Docker Compose with enforcement enabled. The reference program ran in main. All three application containers lacked a default route and failed the external TCP probe. Main could not resolve the opponent. Neither API credentials nor a Docker socket were provided to the containers. Only the host decision process contacted the provider. The monitor sealed before simulator collection.

Each run ended by native termination. The count of accepted actions and the sum of their rewards agreed with the final record. The decoded video contained the initial frame plus one per action. A separate verifier ran with `--network none`, read-only evidence, one CPU and 1 GiB RAM. Each grade had `result_valid=true`, `graded_by_live=1`, zero infrastructure errors, a present monitor and no resource violations. A fresh offline verifier reproduced the reward record. Flipping only the win flag on an evidence copy invalidated that grade.

The native Harbor launch stopped before execution with `network_mode='allowlist' is not supported`. Docker Desktop on WSL2 kernel 6.6.87.2 lacks Harbor's required NFT_FIB_INET support. There is no successful Harbor job result for these trials. No public mode fallback was used. Recheck the launcher on a supported Docker kernel before certifying Harbor job artifacts.

Self-checks on the branch covered 52 frozen tasks with `python ci_checks/check-games.py`, 121 common and scoring tests, 57 Harbor integration tests and 5 opponent tests. To reproduce the checks from the repository root with the project installed, run the following commands. The final launch commands require the dedicated host credential and incur API charges.

```bash
python ci_checks/check-games.py
bash game_first_exam/tests/run.sh common
python game_first_exam/tests/test_game_harbor.py
python game_first_exam/tests/test_game_opponent.py
export RCB_LIMITS_ENFORCE=1
harbor run --game-suite ptcg --standard --family vs-llm -c configs/harbor/oracle.json --plugin game_harbor:GameRecords -y
```

Reflexion and ExpeL both logged five completed unscored games before readiness. The last schema edit only permits null inference fields in the three local tasks. All five remote records were independently regraded with the final verifier images.
