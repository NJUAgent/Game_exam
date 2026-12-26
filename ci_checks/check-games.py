#!/usr/bin/env python3
"""Validate all shipped game suites and frozen tasks without Docker or model calls."""
import subprocess
from concurrent.futures import ThreadPoolExecutor
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import task_conventions as tc
from prepare_games import load_suite


def main():
    errors = tc.check_layout()
    if errors:
        raise ValueError("\n".join(errors))
    # The merged index retains every source's declaration and checks its exact
    # image bindings. Overlapping suites need only one deep check per exam.
    suite, plans = load_suite("all")
    for source in suite.sources:
        print(f"{source['name']}: {len(source['tasks'])} tasks", flush=True)
    tasks = tc.iter_tasks()
    if set(plans) != {p.name for p in tasks}:
        raise ValueError("Frozen tasks and suite union differ")
    del plans
    # Large native catalogs can exceed macOS exec argument limits. Normalize-check
    # every task in bounded batches; the remaining checks discover the full tree.
    for offset in range(0, len(tasks), 200):
        subprocess.run([sys.executable, "scripts/task_conventions.py", "--check",
                        *map(str, tasks[offset:offset + 200])], cwd=ROOT, check=True)
    for args in ([sys.executable, "scripts/files_image.py", "check"],
                 [sys.executable, "scripts/files_image.py", "digest"],
                 [sys.executable, "ci_checks/check-protocol.py"],
                 [sys.executable, "ci_checks/check-resources.py"],
                 [sys.executable, "ci_checks/check-monitor.py", "--tier", "invariants"]):
        subprocess.run(args, cwd=ROOT, check=True)
    def check_task(task):
        # Keep the original checkers and failure semantics. Large catalogs otherwise
        # spend most of CI repeatedly starting Python for each frozen task.
        for check in ("check-task-fields.sh", "check-task-structure.sh", "check-verifier-isolation.sh"):
            subprocess.run(["bash", f"ci_checks/{check}", str(task)], cwd=ROOT, check=True)

    with ThreadPoolExecutor(max_workers=4) as pool:
        for offset in range(0, len(tasks), 200):
            # Bounded batches keep memory small, expose every exception and stop
            # after a failed batch without scheduling the rest of the catalog.
            list(pool.map(check_task, tasks[offset:offset + 200]))
            print(f"task fields/structure/isolation: {min(offset + 200, len(tasks))}/{len(tasks)}", flush=True)
    print(f"PASS: {len(tasks)} frozen game tasks; all suites and shared bindings verified")


if __name__ == "__main__":
    main()
