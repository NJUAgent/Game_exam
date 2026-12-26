# SlimeVolley practice and scored match

Run from the repository root with the project's Harbor 0.31.0 environment and Docker Engine 29. Choose an output directory outside the checkout. A Docker daemon running on another host needs access to that directory through the same filesystem path.

```sh
# Prepare the pinned files used by the practice and official builds.
for image in connection-files game-files slimevolley-files; do
  python scripts/files_image.py build "$image"
done

# Verify both scenarios and the saved practice controller at a shortened cutoff.
python scripts/run_slimevolley_exam.py --smoke --output /path/to/new-smoke-output

# Run one coding agent with the full 1,200-second practice budget.
python scripts/run_slimevolley_exam.py \
  --agent-config configs/harbor/codex-deepseek.json \
  --output /path/to/new-exam-output
```

Protocol 5 is a coding-only workflow outside the frozen suite. The generated practice task uses the shared client contract and restricted Harbor staging. The only additional game endpoint is `/practice/start`, needed to restart A or B without resetting the practice clock. The official service does not register it.

Use a schema-2 Harbor config with exactly one coding agent and, if needed, its one approved model endpoint in `extra_allowed_hosts`. The runner sets the task, resource limits, timeout, and one attempt. Practice ends when the agent finishes or its 1,200 seconds expire. A fresh container launches the saved `gen.py` for up to 240 seconds with the public pixel client. If that file is missing, the evaluator selects `practice_gen.py` from the same collected output directory. The evaluator freezes the selected file under `official/gen.py`. A deterministic `idle` action completes the remaining frames if there is no usable selected file or the controller stops early.

Practice slots `A` and `B` are fixed. The runner samples a separate hidden seed before practice and excludes both practice seeds. For experiments comparing multiple agents on the same held-out scenario, pass `--official-seed-file` with a private file containing one integer. Every run needs a new output directory. Keep the seed file and run logs inaccessible to the practice agents.

The practice job records the Harbor lock, monitor log, runtime images, network policies, per-slot totals and collected files. Its verifier signals successful collection only. Practice games do not contribute to the score or produce videos. The controller runs as an unprivileged user with a read-only root, isolated network, 1 CPU, 1 GiB RAM and a 256-process limit. Only the official simulator can be reached. A separate offline grader reads the sealed evidence and private instance. The host enforces the controller deadline. The official stage records image IDs, exit or timeout status, controller duration, OOM status and the transition to idle actions. Only practice runs under Harbor’s resource monitor.

Read `exam.json` for the independently verified final scoreline (`official.scoreline`), net points, controller outcome, the original filename in `submission_source`, and controller/idle frame counts. The snapshot and scoring evidence are under `official/`, including `official/evidence/replay.mp4`. The Harbor job under `practice-job/` tracks the rehearsal and submission only. A simulator or evaluation infrastructure failure invalidates the run. For the standard task, the SlimeVolley suite gives the agent 1,200 seconds in one scored match. Run with `--plugin game_harbor:GameRecords` to read the scoreline in `game-report/REPORT.md` and `game-report/summary.json`.
