"""Small host-side routing tests, including the real Harbor loader and package hash."""
import asyncio
import contextlib
import hashlib
import io
import shutil
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from types import SimpleNamespace

from harbor.models.job.config import JobConfig
from harbor.models.task.task import Task
from harbor.publisher.packager import Packager

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'scripts'))
import efe
from game_exams import load_exam
import game_instructions as gi
import game_network
import prepare_games
import task_conventions as tc
from game_preflight import validate_local_tasks, validate_task


DIRECT_AGENT = "agents.direct.agent:DirectModelAgent"


class GameBenchInstructions(unittest.TestCase):
    def test_match_routes_and_staged_isolation(self):
        _, plans = prepare_games.load_suite("gamebench")
        self.assertEqual(len(plans), 6)
        for exam in plans.values():
            with self.subTest(task=exam.name), tempfile.TemporaryDirectory() as tmp:
                who = gi.target("codex")
                self.assertEqual(gi.select_instruction(exam.config, who), ("agent_type", "instruction.md"))
                for mode in ("text", "image"):
                    with self.assertRaisesRegex(ValueError, "dedicated"):
                        gi.validate_target(exam, gi.target(DIRECT_AGENT, kwargs={"input_mode": mode}))
                self.assertEqual(exam.config["agent"]["network_mode"], "public")
                staged = game_network.stage(exam.path, Path(tmp), "restricted", instruction_target=who)
                prepared = validate_task(None, staged, prepared=True)
                game_network.validate(staged, prepared.config)
                self.assertEqual(prepared.config["agent"]["allowed_hosts"], ["sim"])
                self.assertIn("Work offline", Task(staged).instruction)
                self.assertNotIn("Network access is open", Task(staged).instruction)

    def test_missing_match_bindings_rejected_even_with_fresh_digest(self):
        for file, name in (("environment/sim/Dockerfile", "santorini/santorini_search.py"),
                           ("tests/Dockerfile", "gamebench/match_metrics.py")):
            with self.subTest(binding=name), tempfile.TemporaryDirectory() as tmp:
                source = tc.task_dir("santorini-towers-i01-standard")
                task = shutil.copytree(source, Path(tmp) / source.name)
                path = task / file
                path.write_text(path.read_text().replace(" /" + name, ""))
                (task / "DIGEST").write_text(tc.digest(task) + "\n")
                with self.assertRaisesRegex(ValueError, "GameBench binding"):
                    validate_task(None, task)


class Instructions(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        room = tc.task_dir("minihack-room-i01-standard")
        self.task = shutil.copytree(room, self.root / "source" / room.name)
        self.toml = self.task / "task.toml"
        self.alts = self.task / "instructions"
        self.special = self.alts / "special.md"
        self.special.write_text("Agent-specific explanation.\n")
        (self.alts / "direct_llm.md").write_text("Text UI explanation.\n")
        with self.toml.open("a") as out:
            out.write('\n[metadata.agent_instructions.by_agent]\n'
                      'codex = "instructions/special.md"\n'
                      '"external:Play" = "instructions/special.md"\n')
        tc.normalize(self.task)
        self.config = tc.task_toml(self.task)

    def image_task(self):
        from agent_fixtures import image_prompt
        return image_prompt(self.root / "vision")

    def test_precedence_unknown_and_external(self):
        for agent, override, reason, source in [
            ("codex", "direct_llm", "agent", "instructions/special.md"),
            ("external:Play", None, "agent", "instructions/special.md"),
            ("my_agent:External", "direct_llm", "agent_type", "instructions/direct_llm.md"),
            ("deepseek-harness", None, "agent_type", "instruction.md"),
            ("unregistered", None, "default", "instruction.md"),
        ]:
            with self.subTest(agent=agent):
                self.assertEqual(gi.select_instruction(self.config, gi.target(agent, override)), (reason, source))
        with self.assertRaisesRegex(ValueError, "invalid game agent type"):
            gi.target("custom", "../coding")

    def test_alternate_content_is_bound_and_normalization_idempotent(self):
        frozen = tc.snapshot(self.task)
        tc.normalize(self.task)
        self.assertEqual(frozen, tc.snapshot(self.task))
        self.special.write_text("New instructions")
        with self.assertRaisesRegex(ValueError, "stale instruction"):
            validate_local_tasks([self.task])
        tc.normalize(self.task)
        self.assertNotEqual(frozen["DIGEST"], (self.task / "DIGEST").read_bytes())
        self.assertEqual(tc.digest(self.task), "sha256:" + Packager.compute_content_hash(self.task)[0])

    def test_missing_empty_undeclared_and_unsafe_alternatives(self):
        # A missing prompt for a different agent must still fail before the job starts.
        for value in ("../secret.md", "solution/solve.sh", "instructions/../instruction.md",
                      "instructions/missing.md", "/tmp/invalid.md", "instructions/other.txt"):
            self.config["metadata"]["agent_instructions"]["by_agent"]["other"] = value
            with self.subTest(path=value), self.assertRaises(ValueError):
                gi.validate_instructions(self.task, self.config)
        extra = self.alts / "extra.md"
        extra.write_text("Unbound")
        with self.assertRaisesRegex(ValueError, "undeclared"):
            validate_local_tasks([self.task])
        extra.unlink()
        self.special.write_text("  ")
        with self.assertRaisesRegex(ValueError, "empty"):
            validate_local_tasks([self.task])
        self.special.unlink()
        self.special.symlink_to(self.task / "instruction.md")
        with self.assertRaisesRegex(ValueError, "unsafe"):
            validate_local_tasks([self.task])

    def test_staged_prompts_are_independent_and_lock_matches_harbor(self):
        before = tc.snapshot(self.task)
        for mode, agent, prefix in [("restricted", "codex", "Agent-specific"),
                                     ("public", "external:Play", "Agent-specific"),
                                     ("restricted", "direct", "Text UI")]:
            with self.subTest(mode=mode, agent=agent):
                copy = game_network.stage(self.task, self.root / agent, mode, instruction_target=gi.target(agent, "direct_llm"))
                self.assertFalse((copy / "instructions").exists())
                config = tc.task_toml(copy)
                info = gi.instruction_record(copy, config, agent)
                data = Task(copy).instruction
                self.assertTrue(data.startswith(prefix))
                self.assertEqual("Work offline" in data, mode == "restricted")
                self.assertEqual("Network access is open" in data, mode == "public")
                self.assertIn("600 seconds", data)
                self.assertIn("## Resources", data)
                self.assertEqual(hashlib.sha256(data.encode()).hexdigest(), info["effective_sha256"])
                self.assertEqual(info["exam_digest"], tc.digest(self.task))
                self.assertEqual(info["source_sha256"], hashlib.sha256((self.task / info["source"]).read_bytes()).hexdigest())
                self.assertEqual((copy / "DIGEST").read_text().strip(), "sha256:" + Packager.compute_content_hash(copy)[0])
                validate_task(None, copy, prepared=True)
        self.assertEqual(before, tc.snapshot(self.task))

    def test_guard_stops_mismatched_agent_and_changed_prompt(self):
        copy = game_network.stage(self.task, self.root / "copy", instruction_target=gi.target("codex"))
        job = SimpleNamespace(config=JobConfig.model_validate({"tasks": [{"path": str(copy)}],
                                                                "agents": [{"name": "codex"}]}))
        guard = gi.InstructionGuard()
        asyncio.run(guard.on_job_start(job))
        job.config.agents[0].name = "oracle"
        with self.assertRaisesRegex(ValueError, "different agent"):
            asyncio.run(guard.on_job_start(job))
        (copy / "instruction.md").write_text("Changed")
        with self.assertRaisesRegex(ValueError, "invalid prepared"):
            gi.instruction_record(copy, tc.task_toml(copy), "codex")

    def test_delivery_separates_exam_source_harbor_and_agent_template(self):
        from game_evidence import delivery_record
        self.special.write_text("<!-- canary -->\nSpecific instruction.\n")
        tc.normalize(self.task)
        copy = game_network.stage(self.task, self.root / "copy", "restricted",
                                  instruction_target=gi.target("codex"))
        template = self.root / "agent.j2"
        template.write_text("Agent wrapper {{ instruction }}")
        config = JobConfig.model_validate({"agents": [{"name": "codex",
            "kwargs": {"prompt_template_path": str(template)}}]})
        info = delivery_record(copy, tc.task_toml(copy), config)
        self.assertEqual(info["default_sha256"], hashlib.sha256((self.task / "instruction.md").read_bytes()).hexdigest())
        self.assertEqual(info["source_sha256"], hashlib.sha256(self.special.read_bytes()).hexdigest())
        self.assertEqual(info["effective_sha256"], hashlib.sha256((copy / "instruction.md").read_bytes()).hexdigest())
        self.assertIn("canary", (copy / "instruction.md").read_text())
        self.assertNotIn("canary", Task(copy).instruction)
        self.assertEqual(info["harbor_instruction_sha256"], hashlib.sha256(Task(copy).instruction.encode()).hexdigest())
        self.assertNotEqual(info["effective_sha256"], info["harbor_instruction_sha256"])
        self.assertEqual(info["agent_prompt_template"]["sha256"], hashlib.sha256(template.read_bytes()).hexdigest())
        template.write_text("New wrapper {{ instruction }}")
        updated = delivery_record(copy, tc.task_toml(copy), config)
        self.assertNotEqual(info["agent_prompt_template"], updated["agent_prompt_template"])
        self.assertEqual(info["harbor_instruction_sha256"], updated["harbor_instruction_sha256"])

    def test_legacy_exam_has_source_evidence_without_pinning_an_agent(self):
        from game_evidence import delivery_record
        source = tc.task_dir("minihack-river-i01-standard")
        self.assertNotIn("agent_instructions", tc.task_toml(source)["metadata"])
        before = tc.snapshot(source)
        for network in ("public", "restricted"):
            copy = game_network.stage(source, self.root / network, network)
            for agent in ("codex", "external:NewAgent"):
                config = JobConfig.model_validate({"agents": [{"name": agent}]})
                record = delivery_record(copy, tc.task_toml(copy), config)
                self.assertEqual(record["agent_id"], agent)
                self.assertEqual(record["source_sha256"], hashlib.sha256((source / "instruction.md").read_bytes()).hexdigest())
                self.assertEqual(record["source_sha256"] == record["effective_sha256"], network == "public")
        self.assertEqual(before, tc.snapshot(source))

    def test_agent_only_route_is_not_a_declaration_for_every_coding_agent(self):
        del self.config["metadata"]["agent_instructions"]["by_type"]
        self.assertFalse(gi.declared_for(self.config, "coding"))
        self.assertEqual(gi.select_instruction(self.config, gi.target("claude-code")), ("default", "instruction.md"))
        self.assertEqual(gi.select_instruction(self.config, gi.target("codex")), ("agent", "instructions/special.md"))

    def test_alternate_requires_agent_selection_before_build(self):
        plans = validate_local_tasks([self.task])
        with patch("prepare_games.files_image.build") as build, self.assertRaisesRegex(ValueError, "select an agent"):
            prepare_games.prepare({}, plans, [{"name": self.task.name}], self.root / "test.json")
        build.assert_not_called()
        with self.assertRaisesRegex(ValueError, "prepare this agent"):
            gi.instruction_record(self.task, self.config, "codex")

    def test_recorded_inferred_type_must_follow_registry(self):
        copy = game_network.stage(self.task, self.root / "copy", instruction_target=gi.target("codex"))
        config = tc.task_toml(copy)
        config["metadata"][gi.SELECTION]["agent_type"] = "direct_llm"
        with self.assertRaisesRegex(ValueError, "agent type differs"):
            gi.instruction_record(copy, config, "codex")

    def cli(self, args, expected=0):
        with patch("efe.harbor") as launch, patch("efe.prepull") as pull, patch("prepare_games.files_image.build") as build, \
                contextlib.redirect_stdout(io.StringIO()) as out, contextlib.redirect_stderr(io.StringIO()) as err:
            self.assertEqual(efe.run(args), expected, err.getvalue())
            launch.assert_not_called()
            pull.assert_not_called()
            build.assert_not_called()
        return out.getvalue()

    def test_filters_distinguish_legacy_and_declared_targets(self):
        args = ["--game-suite", "minihack", "--standard", "--list"]
        self.assertIn("minihack-river", self.cli(args))
        self.assertEqual(self.cli(args + ["--for-agent-type", "coding"]).strip(), self.task.name)
        self.cli(args + ["--for-agent-type", "cua"], 2)
        text = self.cli(["--game-suite", "minihack", "--family", "river", "-a", "codex", "--show-instruction"])
        self.assertIn("instruction.md (default)", text)

    def test_preview_matches_cli_override_without_model_or_docker(self):
        args = ["-p", str(self.task), "-c", str(ROOT / "configs/harbor/deepseek-harness-native.json"),
                "--show-instruction"]
        self.assertIn("agent=deepseek-harness · type=coding · instruction.md (agent_type)", self.cli(args))
        text = self.cli(args + ["-a", "codex"])
        self.assertIn("agent=codex · type=coding · instructions/special.md (agent)", text)
        self.assertIn("Agent-specific explanation.", text)
        self.assertIn("Work offline", text)
        self.assertNotIn("Text UI explanation", text)
        self.assertIn("Text UI explanation", self.cli(args + ["-a", "local:Test", "--game-agent-type=direct_llm"]))

    def test_custom_kwarg_routes_without_import_or_default_fallback(self):
        registry = self.root / "agents.toml"
        registry.write_text(
            '[agents."not_installed:Player"]\ntype_from = "view"\n'
            '[agents."not_installed:Player".variants]\n'
            'grid = {type = "arrows"}\nother = {type = "other"}\n'
        )
        body = self.toml.read_text()
        self.toml.write_text(body.replace('[metadata.agent_instructions.by_type]',
            '[metadata.agent_instructions.by_type]\narrows = "instructions/special.md"'))
        self.enterContext(patch.object(gi, "AGENTS", registry))
        gi._registry.cache_clear()
        self.addCleanup(gi._registry.cache_clear)
        tc.normalize(self.task)
        with patch("harbor.agents.factory._import_agent_class") as load:
            base = ["-p", str(self.task), "-a", "not_installed:Player", "--show-instruction"]
            result = self.cli([*base, "--ak", "view=grid"])
            self.assertIn("type=arrows · instructions/special.md", result)
            self.cli([*base, "--ak", "view=other"], 2)
            self.cli([*base, "--ak", "view=grid", "--game-agent-type", "coding"], 2)
            profile = JobConfig(agents=[{"import_path": "not_installed:Player", "kwargs": {"view": "grid"}}])
            who = efe._instruction_target(profile, {}, [load_exam(self.task)])
            copy = game_network.stage(self.task, self.root / "grid", instruction_target=who)
            config = tc.task_toml(copy)
            agent = profile.agents[0]
            self.assertEqual(gi.agent_instruction_record(copy, config, agent)["source"], "instructions/special.md")
            agent.kwargs["view"] = "other"
            with self.assertRaisesRegex(ValueError, "options differ"):
                gi.agent_instruction_record(copy, config, agent)
            load.assert_not_called()

    def test_option_registry_rejects_ambiguous_or_invalid_variants(self):
        registry = self.root / "agents.toml"
        self.enterContext(patch.object(gi, "AGENTS", registry))
        self.addCleanup(gi._registry.cache_clear)
        for variant in ('type = "grid"', 'type = "picture", imagez = true',
                        'type = "picture", images = "true"', 'mode = "standard"'):
            registry.write_text(
                '[agents.player]\ntype_from = "view"\n[agents.player.variants]\n'
                'first = {type = "grid"}\nsecond = {' + variant + '}\n')
            gi._registry.cache_clear()
            with self.subTest(variant=variant), self.assertRaises(ValueError):
                gi.target("player", kwargs={"view": "first"})

    def test_profile_alternatives_preserve_exam_binding_and_legacy_scalar(self):
        registry = self.root / "agents.toml"
        self.enterContext(patch.object(gi, "AGENTS", registry))
        self.addCleanup(gi._registry.cache_clear)

        def configure(profiles):
            registry.write_text(
                '[agents."example:Player"]\ntype_from = "view"\n[agents."example:Player".variants]\n'
                'text = {type = "direct_llm", action_mode = "enum", observation_profile = ' + profiles + '}\n')
            gi._registry.cache_clear()

        configure('["test-v2", "player-crop-9x9-v1"]')
        exam = load_exam(self.task)
        job = JobConfig(agents=[{"import_path": "example:Player", "kwargs": {"view": "text"}}])
        who = efe._instruction_target(job, {}, [exam])
        with patch.dict(exam.instance, observation_profile="test-v2"):
            self.assertEqual(efe._instruction_target(job, {}, [exam]), who)
            with patch.dict(exam.instance["capabilities"], action_mode="text"):
                with self.assertRaisesRegex(ValueError, "incompatible action_mode"):
                    gi.validate_target(exam, who)
        for bad in ("test", "test-v3", ["test-v2"], None):
            with self.subTest(profile=bad), patch.dict(exam.instance, observation_profile=bad):
                with self.assertRaisesRegex(ValueError, "incompatible observation_profile"):
                    gi.validate_target(exam, who)

        copy = game_network.stage(self.task, self.root / "copy", instruction_target=who)
        config = tc.task_toml(copy)
        configure('"player-crop-9x9-v1"')
        record = gi.agent_instruction_record(copy, config, job.agents[0])
        self.assertEqual(record["source"], "instructions/direct_llm.md")
        configure('"test-v2"')
        with self.assertRaisesRegex(ValueError, "incompatible observation_profile"):
            gi.agent_instruction_record(copy, config, job.agents[0])

    def test_profile_alternatives_are_explicit_and_unique(self):
        registry = self.root / "agents.toml"
        self.enterContext(patch.object(gi, "AGENTS", registry))
        self.addCleanup(gi._registry.cache_clear)
        for profiles in ('[]', '["p", "p"]', '[""]', '[" p"]', '["p", 1]', '[["p"]]',
                         'true', '""', '"*"', '["p-?"]'):
            registry.write_text(
                '[agents.player]\ntype_from = "view"\n[agents.player.variants]\n'
                'text = {type = "grid", observation_profile = ' + profiles + '}\n')
            gi._registry.cache_clear()
            with self.subTest(profiles=profiles), self.assertRaisesRegex(ValueError, "observation_profile"):
                gi.target("player", kwargs={"view": "text"})

    def test_direct_preview_uses_real_input_mode_and_preserves_coding_prompt(self):
        for path, mode, kind in [
            (self.task, "text", "direct_llm"),
            (self.image_task(), "image", "direct_vlm"),
        ]:
            with self.subTest(mode=mode), patch("harbor.agents.factory._import_agent_class") as load:
                args = ["-p", str(path), "--show-instruction"]
                direct = [*args, "-a", DIRECT_AGENT, "--ak", f"input_mode={mode}"]
                preview = self.cli(direct)
                self.assertIn(f"type={kind} · instructions/{kind}.md (agent_type)", preview)
                self.assertIn("## Time limit", preview)
                self.assertNotIn("/app/output/gen.py", preview)
                self.assertEqual(preview, self.cli([*direct, "--game-agent-type", kind]))
                default = (path / "instruction.md").read_text().split("## External material")[0].strip()
                self.assertIn(default, self.cli([*args, "-a", "claude-code"]))
                self.cli([*direct, "--game-agent-type", "coding"], 2)
                load.assert_not_called()

    def test_direct_rejects_invalid_mode_profile_and_unrouted_exams_before_pull(self):
        args = ["-p", str(self.task), "-a", DIRECT_AGENT]
        self.cli(args, 2)
        self.cli([*args, "--ak", "input_mode=other"], 2)
        self.cli([*args, "--ak", "input_mode=image"], 2)
        self.cli(["-p", str(self.image_task()), "-a", DIRECT_AGENT, "--ak", "input_mode=text"], 2)

    def test_unrouted_exams_before_pull(self):
        for name in ("minihack-river-i01-standard", "minihack-room-i01-privileged",
                     "crafter-survival-i01-standard", "crafter-survival-i01-realtime"):
            mode = "image" if name.startswith("crafter-") else "text"
            self.cli(["-p", str(tc.task_dir(name)), "-a", DIRECT_AGENT, "--ak", f"input_mode={mode}"], 2)

    def test_incompatible_agent_combinations(self):
        for mode in ("image", "text"):
            with self.subTest(mode=mode), self.assertRaisesRegex(ValueError, "one Harbor"):
                efe._instruction_target(JobConfig(agents=[
                    {"import_path": DIRECT_AGENT, "kwargs": {"input_mode": "text"}},
                    {"name": DIRECT_AGENT if mode == "image" else "oracle", "kwargs": {"input_mode": mode}},
                ]), {}, [load_exam(self.task)])

    def test_direct_guard_and_evidence_recheck_final_config(self):
        from game_evidence import delivery_record
        profile = JobConfig(agents=[{"import_path": DIRECT_AGENT, "kwargs": {"input_mode": "text"}}])
        who = efe._instruction_target(profile, {}, [load_exam(self.task)])
        self.assertFalse(who.explicit)
        copy = game_network.stage(self.task, self.root / "direct", instruction_target=who)
        config = tc.task_toml(copy)
        validate_task(None, copy, prepared=True)
        job = SimpleNamespace(config=JobConfig(tasks=[{"path": copy}], agents=profile.agents))
        guard = gi.InstructionGuard()
        asyncio.run(guard.on_job_start(job))
        self.assertEqual(delivery_record(copy, config, job.config)["agent_type"], "direct_llm")
        for task in (self.task, self.image_task()):
            with self.assertRaisesRegex(ValueError, "prepare this agent"):
                delivery_record(task, tc.task_toml(task), job.config)
        job.config.agents[0].kwargs["input_mode"] = "image"
        with self.assertRaisesRegex(ValueError, "options differ"):
            asyncio.run(guard.on_job_start(job))
        with self.assertRaisesRegex(ValueError, "options differ"):
            delivery_record(copy, config, job.config)

    def test_legacy_multi_agent_job_can_share_default_on_direct_pilots(self):
        paths = [self.image_task(), tc.task_dir("minihack-room-i01-standard")]
        config = JobConfig(agents=[{"name": "oracle"}, {"name": "nop"}, {"name": "claude-code"}])
        who = efe._instruction_target(config, {}, [load_exam(task) for task in paths])
        self.assertEqual(who, gi.target(None))
        for path in paths:
            staged = game_network.stage(path, self.root / "shared", instruction_target=who)
            cfg = tc.task_toml(staged)
            validate_task(None, staged, prepared=True)
            for agent in config.agents:
                self.assertEqual(gi.agent_instruction_record(staged, cfg, agent)["source"], gi.DEFAULT)
            with self.assertRaisesRegex(ValueError, "prepare this agent"):
                gi.instruction_record(staged, cfg, DIRECT_AGENT)
        mixed = JobConfig(agents=[{"name": "oracle"}, {"name": "codex"}])
        with self.assertRaisesRegex(ValueError, "one Harbor agent identity"):
            efe._instruction_target(mixed, {}, [load_exam(self.task)])

    def test_native_clock_binds_cua_and_viewer_at_preflight(self):
        from agent_fixtures import canvas_exam
        exam = canvas_exam(self.root / "canvas")
        for agent in ("agents.cua.agent:CUAAgent", "agents.cua.viewer:ViewerAgent"):
            who = gi.target(agent, kwargs={"interface": "canvas"})
            gi.validate_target(exam, who)
            with patch.dict(exam.instance, engine_clock="action-stepped"):
                with self.assertRaisesRegex(ValueError, "incompatible timing"):
                    gi.validate_target(exam, who)
        room = load_exam(self.task)
        with patch.dict(room.instance, engine_clock="native-wall-clock"):
            with self.assertRaisesRegex(ValueError, "incompatible timing"):
                gi.validate_target(room, gi.target(DIRECT_AGENT, kwargs={"input_mode": "text"}))

    def test_direct_checks_profile_and_dedicated_agent_route(self):
        who = gi.target(DIRECT_AGENT, kwargs={"input_mode": "text"})
        exam = load_exam(self.task)
        routes = exam.agent_instructions
        routes["by_type"]["direct_llm"] = "instruction.md"
        with self.assertRaisesRegex(ValueError, "dedicated"):
            gi.validate_target(exam, who)
        routes["by_agent"][DIRECT_AGENT] = "instructions/special.md"
        gi.validate_target(exam, who)
        for key, value in (("action_mode", "program"), ("images", True), ("timing", "realtime")):
            with self.subTest(field=key), patch.dict(exam.instance["capabilities"], {key: value}):
                with self.assertRaisesRegex(ValueError, "incompatible"):
                    gi.validate_target(exam, who)
        for data, key in ((exam.instance, "observation_profile"), (exam.instance, "protocol"),
                          (exam.config["metadata"], "protocol")):
            with self.subTest(field=key), patch.dict(data, {key: "unsupported"}):
                with self.assertRaisesRegex(ValueError, f"incompatible {key}"):
                    gi.validate_target(exam, who)


if __name__ == "__main__":
    unittest.main()
