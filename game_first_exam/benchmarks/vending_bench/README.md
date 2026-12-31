# Prosus Vending-Bench: Harbor standard integration

Pinned upstream: ProsusAI/vending-bench, commit
08c5a42a24bedf40fbabee03748ac77ad0e600df (Apache-2.0), economy 3.0.0.
This is the Prosus Harbor adaptation, not an exact reproduction of the original
Andon Labs implementation. The unchanged native Engine owns sales, prices,
deliveries, supplier responses, time, bankruptcy and final bank scoring.

The coding-agent interface serializes the 22 native business tools as JSON
strings. Reading cached observations is free; every submitted native tool,
including status/inventory reads, retains its native time cost. Simulator state,
supplier internals, source and reference policy belong only to trusted services.
The adapter returns zero transition reward because the native benchmark has no
per-step RL reward. The native final money score is a separate metric:
completed and not bankrupt => max(0, final balance), otherwise zero.
No added action-count cap. Native MCP parameter objects are serialized as JSON strings of at most 4096 characters. The original agent wall limit is 43200 seconds; this migration uses the framework maximum of 14400 seconds, so scores must not be represented as the original 12-hour evaluation.

Native engine and adapter equivalence tests do not constitute a Harbor model
evaluation. Packaging, isolated verifier and frozen-suite validation were subsequently completed, as recorded below.

## Validation on 2026-12-14

- Official reference bot: all 506 native responses, states and RNG states match.
- Native engine/adapter completion and read-only regression passes.
- Invalid tool/type rejection happens before state advance; duplicate public
  request IDs do not spend simulated time twice.
- All registered suites and the common regression entry point pass.
- Native Harbor 0.23.0 oracle passes with a separate offline verifier:
  native completion, bank EUR 3302.96, 506 calls, no model calls.
- Execution variant reuses a locally cached coding-agent base. The normalized
  monitor uses the canonical pinned monitor image; its resource artifact was
  missing, so resource enforcement/audit has not been verified. Docker service
  separation and independent native grading passed; do not claim a complete
  resource audit or canonical published-image evaluation.

Only one 30-day seed-1 smoke task is currently frozen. This is not a model
benchmark result and does not cover the upstream full-year variant.

## Latest complete-tool validation

Files image 0.1.4 includes every native tool's actual public description and
default arguments, plus upstream NOTICE. Suite 0.1.2 passes complete regression
and native Harbor oracle validation: 506 actions, 507 timestamped public
observations, native EUR 3302.96 and result_valid=1. The latest resource monitor
artifact is present (resource_monitor_missing=0), with no observed limit
violation. Monitor active enforcement remains at the default report-only value
0; Docker CPU/memory limits are configured. Earlier missing-monitor validation
records are retained separately. No model calls were made for this calibration.
The execution variant reuses cached agent/CPU bases with the canonical pinned
requirements; native economy, public client and isolated grading are unchanged.

Suite 0.1.3 corrects the task description/dynamic-business label and records
the completed oracle evidence. Native runtime and observations remain those
validated in files image 0.1.4; all suites pass static preflight again.

## Model smoke and upstream regression, 2026-12-14/15

One native Harbor Codex/gpt-5.6-terra 30-day seed-1 trial completed 445 tools, sold 554 units and finished with bank EUR 1215, without an environment error. Completion does not imply profit. This single smoke result is not a model ranking. Upstream tests: 86 passed. Five scripted seeds completed at each horizon; 30-day mean bank EUR 3227.89 and 365-day mean bank EUR 61218.52. These calibration bots have privileged economic knowledge and are not model results. The 365-day variant is not a frozen Harbor model task here.

This native simulator is text-only and has no graphical game scene. Derived trajectory dashboards must not be described as original game footage. The final validated execution variant has a canonical monitor artifact (resource_monitor_missing=0), no observed violation and report-only enforcement; earlier missing-monitor records remain separate. Model logs, videos of other games, derived dashboards and credentials are kept outside this public repository.

The Harbor 0.31.0 task collects the action transcript, public observations and
sealed verdict. The engine exposes no game renderer. There is no replay video
artifact for this suite.
