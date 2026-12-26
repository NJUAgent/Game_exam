"""Harbor's native job plugin: supplemental game provenance and derived scores only."""

import json
from pathlib import Path

import game_network
from game_evidence import PROVENANCE_SCHEMA, agent_identity, delivery_record
from game_preflight import validate_local_tasks
from game_run_status import set_report_job, validate_request
from game_reports import write_harbor_report
from game_runtime import RuntimeCapture, report_code_metadata, report_scope, runner_metadata, validate_report_code


async def report_inputs(config, *, preview=False):
    """Check frozen tasks and delivery without starting a Job or accessing model credentials in preview."""
    tasks = list(config.tasks)
    for dataset in config.datasets:
        if preview and not dataset.is_local():
            raise ValueError("game reports require local frozen task directories")
        tasks.extend(await dataset.get_task_configs())
    if any(entry.path is None or entry.git_url or entry.name for entry in tasks):
        raise ValueError("game reports require local frozen task directories")
    paths = [entry.path for entry in tasks]
    validate_request(config, paths)
    networks = set()
    instructions = {}
    benchmarks = set()
    for task, task_config, instance in validate_local_tasks(paths, prepared=True).values():
        benchmarks.add(instance["benchmark"])
        instructions[task.name] = delivery_record(task, task_config, config)
        if task_config["agent"]["network_mode"] == "public":
            networks.add("public")
        else:
            networks.add("restricted")
            game_network.validate(task, task_config)
    if len(networks) > 1:
        raise ValueError("cannot combine public and restricted game trials")
    if "restricted" in networks:
        game_network.validate_run(config, resolve_connections=not preview)
    return networks.pop(), instructions, report_scope(benchmarks, agent_identity(config.agents[0]))


class GameRecords:
    async def on_job_start(self, job):
        network, instructions, scope = await report_inputs(job.config)
        self.job = Path(job.job_dir)
        set_report_job(self.job)
        self.path = self.job / "game-provenance.json"
        if self.path.exists():
            self.provenance = json.loads(self.path.read_text())
            validate_report_code(self.provenance)
            # Resuming a partially captured job would need merging image evidence.
            raise ValueError("use a new job for game reports; existing provenance is preserved")
        runtime = runner_metadata()
        runtime["game_network"] = network
        runtime["agent_extra_allowed_hosts"] = list(job.config.agents[0].extra_allowed_hosts)
        if network == "restricted":
            runtime["harbor_inference_host"] = game_network.inferred_model_host(job.config.agents[0])
        runtime["agent_model_hosts"] = None
        runtime["network_policies"] = {}
        # Harbor records its own version, agent/model, retry policy and task hashes.
        for duplicate in ("harbor_version", "interaction_policy"):
            runtime.pop(duplicate, None)
        self.provenance = {
            "schema": PROVENANCE_SCHEMA,
            "runtime": runtime,
            "instructions": instructions,
            "report_scope": scope,
            "report_code_sha256": report_code_metadata(scope),
            "status": "running",
        }
        self.save()
        self.capture = RuntimeCapture(self.job)
        self.capture.start()
        game_network.phase_records.set((self.job.resolve(), runtime["network_policies"]))

    def save(self):
        self.path.write_text(json.dumps(self.provenance, indent=2) + "\n")

    async def on_job_end(self, job_result):
        try:
            game_network.phase_records.set(None)
            runtime = self.provenance["runtime"]
            runtime["agent_model_hosts"] = game_network.model_hosts(
                runtime["network_policies"], len(self.provenance["instructions"])
            )
            self.provenance["runtime_images"] = self.capture.finish()
            self.save()
            summary = write_harbor_report(self.job)
            self.provenance["evidence_complete"] = summary["evidence_complete"]
            self.provenance["score_complete"] = summary["score_complete"]
            self.provenance["report_status"] = summary["report_status"]
            self.provenance["status"] = "complete" if summary["report_status"] == "complete" else "incomplete"
        except Exception as exc:
            # Harbor logs plugin failures but retains its original result. Make
            # report failures explicit on disk too; never manufacture a grade.
            self.provenance["status"] = "report_error"
            self.provenance["error_type"] = type(exc).__name__
            raise
        finally:
            self.save()
