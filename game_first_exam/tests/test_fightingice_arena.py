"""FightingICE Arena training, evidence, and player-protocol tests."""
import asyncio
from base64 import b64encode
from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path
import socket
from struct import pack, pack_into
import subprocess
import sys
import tempfile
import tomllib
import unittest
from unittest.mock import patch

BENCHMARK = Path(__file__).resolve().parents[1] / "benchmarks/fightingice"
sys.path.insert(0, str(BENCHMARK))
import arena
from adapter import relay
from arena_client import bundle
from arena_runtime import load_model_profile, snapshot, stage_author
from arena_training import Training
from author_grade import grade
from competition_results import ARENA_PROFILE, match_round_count, read_native_match, verify_evidence
from competition_wire import packet, public_state, receive, send
from instance_schema import TASK, RELEASES, instance
from replay import check_recording, match_rounds
from game_instructions import target, validate_target
from game_network import stage, validate
from game_exams import load_exam

IMAGE = 'sha256:' + '1' * 64


class ArenaTests(unittest.TestCase):
    def test_authoring_task(self):
        with tempfile.TemporaryDirectory() as tmp:
            task = Path(tmp) / "task"
            for seconds in (1800, 120):
                with self.subTest(seconds=seconds):
                    source = task / str(seconds) / TASK
                    with patch("arena_runtime.public_tables"):
                        stage_author(source, None, timeout=seconds, codex_version="0.167.1")
                    exam = load_exam(source)
                    with self.assertRaisesRegex(ValueError, 'dedicated'):
                        validate_target(exam, target('agents.direct.agent:DirectModelAgent', kwargs={'input_mode':'text'}))
                    prepared = stage(source, source.parent / "prepared", "restricted",
                                     instruction_target=target("codex"))
                    text = (prepared / "instruction.md").read_text()
                    self.assertIn(f"{seconds} seconds", text)
                    self.assertIn("Work offline", text)
                    config = tomllib.loads((prepared / "task.toml").read_text())
                    validate(prepared, config)
                    self.assertEqual(config["agent"], {
                        "timeout_sec": seconds, "network_mode": "allowlist", "allowed_hosts": ["sim"],
                    })
                    self.assertEqual([x["service"] for x in config["artifacts"]], ["rcb_monitor", "sim"])
                    self.assertEqual(config["verifier"]["network_mode"], "no-network")
                    self.assertIn("@openai/codex@0.167.1", (prepared / "environment/Dockerfile").read_text())
                    self.assertEqual(config["metadata"]["instruction_selection"]["agent_type"], "coding")

    def test_author_verifier_binds_selected_files(self):
        cfg = instance(1800, "a"*64)
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "controller.py").write_text("class AI: pass\n")
            entry = dict(instance=cfg, practice_id=1, files=bundle(root), sha256=snapshot(root))
            self.assertEqual(grade(entry, cfg), 1)
            with self.assertRaises(ValueError):
                grade(entry, {**cfg, "seconds": 1})
            entry["files"]["controller.py"] = b64encode(b"new").decode()
            with self.assertRaises(ValueError):
                grade(entry, cfg)

    def test_single_native_agent_profile(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "profile.json"
            agent = {"name": "codex", "model_name": "deepseek-flash", "extra_allowed_hosts": ["api.deepseek.com"]}
            profile = {"agents": [agent]}
            path.write_text(json.dumps(profile))
            self.assertEqual(load_model_profile(path), profile)
            for invalid in (
                {**profile, "tasks": [{}]}, {**profile, "n_attempts": 2},
                {"agents": [agent, agent]},
                {"agents": [{**agent, "override_timeout_sec": 900}]},
                {"agents": [{**agent, "extra_allowed_hosts": ["*.deepseek.com"]}]},
            ):
                path.write_text(json.dumps(invalid))
                with self.assertRaises(ValueError):
                    load_model_profile(path)

    def test_practice_and_explicit_snapshot_selection(self):
        def play(destination, setups, match, *, timeout):
            self.assertIn("student", setups)
            self.assertEqual(match_round_count(match), 1)
            self.assertGreater(timeout, 0)
            return {"points": [[1, 111, 222, 300]]}

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            source = root / "candidate"
            source.mkdir()
            (source / "controller.py").write_text("revision = 1\n")
            training = Training(root, 1800, play, {}, IMAGE)
            request = training.dispatch
            practice = {"command": "spar", "level": 3}
            with self.assertRaises(ValueError):
                request({"command": "time"})
            asyncio.run(training.start(None))
            self.assertGreater(request({"command": "time"})["remaining_seconds"], 1790)
            first = request({**practice, "side": "p1", "files": bundle(source)})
            self.assertEqual((first["practice_id"], first["outcome"]), (1, "loss"))
            self.assertEqual(request({"command": "submit", "practice_id": 1}), {"accepted_practice_id": 1})
            (source / "controller.py").write_text("revision = 2\n")
            second = request({**practice, "side": "p2", "files": bundle(source)})
            self.assertEqual((second["practice_id"], second["outcome"]), (2, "win"))
            with self.assertRaises(ValueError):
                request({"command": "submit", "practice_id": 88})
            files = {**bundle(source), "../escaped": b64encode(b"no").decode()}
            with self.assertRaises(ValueError):
                request({**practice, "side": "p1", "files": files})
            asyncio.run(training.stop(None))
            with self.assertRaises(ValueError):
                request({"command": "submit", "practice_id": 2})
            self.assertEqual(training.selected, 1)
            self.assertEqual((root / "practice/0001/controller/controller.py").read_text(), "revision = 1\n")
            self.assertFalse((root / "practice/0003/escaped").exists())

    def test_practice_finishing_at_deadline_cannot_replace_selection(self):
        with tempfile.TemporaryDirectory() as tmp:
            def play(*args, **kwargs):
                training.deadline = 0
                return {"points": [[1, 0, 400, 800]]}

            training = Training(Path(tmp), 60, play, {}, IMAGE)
            asyncio.run(training.start(None))
            training.selected = 5
            result = training.dispatch({"command": "spar", "level": 3, "side": "p1",
                                        "files": {"controller.py": b64encode(b"pass").decode()}})
            self.assertIn("error", result)
            self.assertFalse(training.passed)
            self.assertEqual(training.selected, 5)

    def test_import_failure_is_attributed_after_handshake(self):
        with tempfile.TemporaryDirectory() as tmp, socket.socket(socket.AF_UNIX) as server:
            path = str(Path(tmp) / "play.sock")
            server.bind(path)
            server.listen()
            server.settimeout(5)
            # Simulate the worker's isolated path, without mounting a real /submission.
            (Path(tmp) / "socket.py").write_text("raise RuntimeError('shadowed socket')")
            (Path(tmp) / "controller.py").write_text("raise RuntimeError('controller import')")
            wire = Path(tmp) / "competition_wire.py"
            wire.write_text((BENCHMARK / wire.name).read_text().replace('"/submission"', repr(tmp)))
            result = subprocess.run([sys.executable, "-I", str(wire), path, "1"],
                                    capture_output=True, timeout=10)
            self.assertNotEqual(result.returncode, 0)
            self.assertIn(b"controller import", result.stderr)
            with server.accept()[0] as peer:
                self.assertEqual(peer.recv(1), b"")

    def test_schedule_score_and_forfeits(self):
        rows = arena.schedule(["gamma", "alpha", "beta"])
        with self.assertRaises(ValueError):
            arena.schedule(["alpha", "keyboard"])
        self.assertEqual(len(rows), 6)
        with self.assertRaises(ValueError):
            match_round_count({**rows[0], "league": "speedrun"})
        for name in ("alpha", "beta", "gamma"):
            self.assertEqual(sum(row["p1"] == name for row in rows), 2)
            self.assertEqual(sum(row["p2"] == name for row in rows), 2)
        draw = {"points": [[n, 100, 100, 3600] for n in (1, 2, 3)], "forfeits": [], "missing_round_callbacks": {}}
        board = arena.report(rows, [draw] * 6, {})
        self.assertEqual(board["standings"], [{"rank": 1, "controllers": ["alpha", "beta", "gamma"]}])
        win = {**draw, "points": [[1, 100, 0, 3600], [2, 40, 0, 100], [3, 0, 400, 500]]}
        board = arena.report(rows, [win, {**draw, "forfeits": ["beta"]}, *([draw] * 4)], {})
        self.assertEqual(board["controllers"]["alpha"]["points"], 8)
        self.assertEqual(board["controllers"]["alpha"]["round_difference"], 1)
        self.assertEqual(board["controllers"]["alpha"]["hp_difference"], -260)
        self.assertEqual(board["matches"][1]["match_points"], {"beta": 0, "alpha": 3})
        double = arena.report(rows, [{**win, "forfeits": ["alpha", "beta"]}, *([draw] * 5)], {})
        self.assertEqual(double["matches"][0]["match_points"], {"alpha": 0, "beta": 0})
        self.assertEqual(double["controllers"]["alpha"]["hp_difference"], 0)
        with self.assertRaises(ValueError):
            arena.report(rows, [draw] * 5, {})

    def test_frozen_roster_rejects_code_changes_and_symlinks(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            event = root / "event"
            manifests = {}
            for name in ("alpha", "beta"):
                source = event / "controllers" / name
                source.mkdir(parents=True)
                (source / "controller.py").write_text("class AI: pass\n")
                manifests[name] = dict(profile=ARENA_PROFILE, sha256=snapshot(source), model={},
                                       trial_id=name, seconds=1800, image=IMAGE, resource_enforced=0,
                                       runtime_sha256=arena.load_contract("fightingice").runtime_hash())
            rows = arena.frozen_rows(manifests)
            with self.assertRaises(ValueError):
                arena.frozen_rows({**manifests, "beta": {**manifests["beta"], "seconds": 1}})
            arena.dump(event / "schedule.json", rows)
            arena.dump(event / "provenance.json", dict(profile=ARENA_PROFILE, submissions=manifests,
                                                       release_sha256=RELEASES, image=IMAGE))
            self.assertEqual(arena.frozen(event)[0], rows)
            (event / "controllers/alpha/controller.py").write_text("changed\n")
            with self.assertRaisesRegex(ValueError, "controller files changed"):
                arena.frozen(event)
            source = event / "controllers/alpha"
            (source / "link.py").symlink_to(source / "controller.py")
            with self.assertRaises(ValueError):
                snapshot(source)

    def test_verifier_separates_forfeit_from_invalid_engine_evidence(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            stem = "HPMode_alpha_beta_2026.12.24-12.34.56"
            point_file = root / f"engine/log/point/{stem}.csv"
            point_file.parent.mkdir(parents=True)
            point_file.write_text("1,0,20,100\n2,0,20,100\n3,0,20,100\n")
            points = [[number, 0, 20, 100] for number in (1, 2, 3)]
            replay = root / f"engine/log/replay/{stem}.dat"
            replay.parent.mkdir()
            data = bytearray(pack(">6i", -1, 400, 0, -1, 400, 0) + bytes(12000))
            for i in (1, 2, 3):
                pack_into(">i", data, 24 + i * 4000 - 17, 20)
            replay.write_bytes(data)
            match = arena.schedule(["alpha", "beta"])[0]
            callbacks = {side: {"callbacks": 300, "controller_disconnected": side == "2",
                                "round_results": points} for side in ("1", "2")}
            result = root / "match-result.json"
            native = read_native_match(root / "engine/log", match)
            result.write_text(json.dumps({**native, "callbacks": callbacks}))
            (root / "controller-exits.json").write_text('{"1": 0, "2": 1}')
            self.assertEqual(verify_evidence(root, match)["forfeits"], ["beta"])
            with self.assertRaisesRegex(ValueError, "seats"):
                verify_evidence(root, {**match, "p1": "beta", "p2": "alpha"})
            with self.assertRaises(ValueError):
                verify_evidence(root, {**match, "game": 2})
            callbacks["1"]["round_results"] = points[:2]
            result.write_text(json.dumps({**native, "callbacks": callbacks}))
            self.assertEqual(verify_evidence(root, match)["missing_round_callbacks"]["1"], [3])
            callbacks["2"]["round_results"] = [[1, 0, 99, 100]]
            result.write_text(json.dumps({**native, "callbacks": callbacks}))
            with self.assertRaisesRegex(ValueError, "native round callbacks disagree"):
                verify_evidence(root, match)
            result.write_text(json.dumps({**native, "callbacks": {**callbacks, "2": callbacks["1"]}}))
            data[32] ^= 1  # Not a round-end HP byte: only the sealed digest catches this change.
            replay.write_bytes(data)
            with self.assertRaisesRegex(ValueError, "engine result disagrees"):
                verify_evidence(root, match)

    def test_replay_export_binds_native_recording_to_score(self):
        rounds = match_rounds({"rounds": [[1, 0, 300, 1], [2, 400, 0, 1], [3, 400, 400, 1]]})
        data = bytearray(pack(">6i", -1, 400, 0, -1, 400, 0) + bytes(120))
        for row in rounds:
            offset = 24 + (row["round"] - 1) * 40
            pack_into(">i", data, offset + 3, row["p1_hp"])
            pack_into(">i", data, offset + 23, row["p2_hp"])
        pack_into(">i", data, 27, -5)  # Native replay retains damage below zero.
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "match.dat"
            path.write_bytes(data)
            check_recording(path, rounds)
            with self.assertRaisesRegex(ValueError, "verified round 1"):
                check_recording(path, [{**rounds[0], "p2_hp": 299}, *rounds[1:]])
            pack_into(">i", data, 8, 3)
            path.write_bytes(data)
            with self.assertRaisesRegex(ValueError, "character header"):
                check_recording(path, rounds)
            path.write_bytes(data[:-1])
            with self.assertRaisesRegex(ValueError, "replay size"):
                check_recording(path, rounds)

    def test_packet_limit_and_no_privileged_state(self):
        from pyftg.models.enums.flag import Flag
        from pyftg.protoc.service_pb2 import PlayerGameState

        native = PlayerGameState(state_flag=Flag.PROCESSING.value, is_control=True)
        native.frame_data.current_frame_number = 6
        native.non_delay_frame_data.current_frame_number = 20
        native.screen_data.SetInParent()
        native.audio_data.SetInParent()
        flag, public = public_state(native)
        self.assertEqual(flag, Flag.PROCESSING)
        self.assertEqual(public.frame_data.current_frame_number, 6)
        self.assertTrue(public.is_control)
        for field in ("non_delay_frame_data", "screen_data", "audio_data"):
            self.assertFalse(public.HasField(field))
        left, right = socket.socketpair()
        with left, right:
            send(left, public.SerializeToString())
            self.assertEqual(PlayerGameState.FromString(packet(right)), public)
            send(left, b"x" * 129)
            with self.assertRaises(ValueError):
                packet(right, 128)

    def test_relay_passes_native_events_and_returns_only_keys(self):
        from pyftg.models.enums.flag import Flag
        from pyftg.protoc.message_pb2 import GrpcKey
        from pyftg.protoc.service_pb2 import PlayerGameState

        engine, trusted_engine = socket.socketpair()
        player, trusted_player = socket.socketpair()
        with engine, trusted_engine, player, trusted_player, ThreadPoolExecutor() as pool:
            for sock in (engine, trusted_engine, player, trusted_player):
                sock.settimeout(2)
            future = pool.submit(relay, trusted_engine, trusted_player, {"p1": "a", "p2": "b"})
            for flag in (Flag.INITIALIZE, Flag.PROCESSING, Flag.GAME_END):
                message = PlayerGameState(state_flag=flag.value)
                if flag == Flag.INITIALIZE:
                    message.game_data.ai_names.extend(["a", "b"])
                    message.game_data.character_names.extend(["GARNET", "GARNET"])
                if flag == Flag.PROCESSING:
                    message.audio_data.SetInParent()
                if flag == Flag.GAME_END:
                    message.round_result.current_round = 3
                    message.round_result.remaining_hps.extend([300, 0])
                    message.round_result.elapsed_frame = 100
                engine.sendall(b"\1")
                send(engine, message.SerializeToString())
                self.assertEqual(receive(player, 1), b"\1")
                public = PlayerGameState.FromString(packet(player))
                self.assertEqual(public.state_flag, flag.value)
                self.assertFalse(public.HasField("audio_data"))
                if flag == Flag.PROCESSING:
                    key = GrpcKey()
                    key.A = True
                    send(player, key.SerializeToString())
                    self.assertEqual(GrpcKey.FromString(packet(engine)), key)
            engine.sendall(b"\0")
            self.assertEqual(receive(player, 1), b"\0")
            self.assertEqual(future.result(), {"callbacks": 1, "controller_disconnected": False,
                                               "round_results": [[3, 300, 0, 100]]})


if __name__ == "__main__":
    unittest.main()
