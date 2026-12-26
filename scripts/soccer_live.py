"""Run native Soccer Arena live matches, with one Harbor trial per leg."""
import contextlib
import json
import subprocess
import tempfile
import time
import uuid
from pathlib import Path

from soccer_harbor import file_digest, harbor_env, trial_record
from metric_rules import validate_leg


def run_live_leg(node, harbor, profile, directory, config, engine, seed, side, repeat,
                 starter, opponent, image, referee_env, verify_replay, task_digest):
    prefix = "soccer-live-" + uuid.uuid4().hex
    out = directory / f"leg-{seed}-{side}-{repeat}"
    kickoff = directory / (out.name + ".kickoff")
    agent_end = directory / (out.name + ".agent-end")
    hashes = [file_digest(starter), file_digest(opponent)]
    if side == "away":
        hashes.reverse()
    name = prefix
    with tempfile.TemporaryDirectory(prefix="sa-") as private:
        socket_dir = Path(private)
        referee = [node, str(engine / "play.js"), "--brain", str(starter), "--opponent", str(opponent),
                   "--side", side, "--seed", str(seed), "--repeat", str(repeat), "--mode", "live",
                   "--worker-image", image, "--worker-prefix", prefix, "--out", str(out),
                   "--live-socket-dir", private, "--kickoff-file", str(kickoff), "--agent-end-file", str(agent_end)]
        agent = [harbor, "run", "-c", str(config), "-c", str(profile), "--jobs-dir", str(directory / "jobs"),
                 "--job-name", name, "--plugin", "soccer_harbor:SoccerRecords", "-y"]
        env = harbor_env()
        env["SOCCER_SOCKET_DIR"] = private
        env["SOCCER_KICKOFF_FILE"] = str(kickoff)
        env["SOCCER_AGENT_END_FILE"] = str(agent_end)
        with out.with_suffix(".log").open("x") as log:
            process = subprocess.Popen(referee, stdout=log, stderr=subprocess.STDOUT, env=referee_env)
            try:
                for _ in range(2600):
                    if (socket_dir / "arena.sock").is_socket():
                        break
                    if process.poll() is not None:
                        raise RuntimeError("live referee exited before binding")
                    time.sleep(0.1)
                else:
                    raise RuntimeError("live referee socket was unavailable")
                subprocess.run(agent, env=env, check=True, timeout=3600)
                if not kickoff.is_file():
                    raise RuntimeError("Harbor did not start the live match")
                process.wait(timeout=900)
                if process.returncode:
                    raise RuntimeError("live referee failed")
                trial = trial_record(directory / "jobs" / name, "soccer-arena-vs-baseline-i01-realtime", task_digest)
                replay = json.loads((out / "result.json").read_text())
                validate_leg(replay, seed, side, hashes, repeat=repeat, live=True)
                verify_replay(out / "replay.arena.gz", replay, require_orders=True)
            except (OSError, ValueError, KeyError, RuntimeError, subprocess.SubprocessError) as exc:
                return {"status": "infrastructure_error", "seed": seed, "side": side, "repeat": repeat,
                        "job": name, "error": str(exc)}
            finally:
                if process.poll() is None:
                    process.terminate()
                    with contextlib.suppress(subprocess.TimeoutExpired):
                        process.wait(timeout=5)
                    if process.poll() is None:
                        process.kill()
                        process.wait()
                with contextlib.suppress(OSError, subprocess.SubprocessError):
                    subprocess.run(["docker", "rm", "-f", prefix + "-0", prefix + "-1", prefix + "-validate"],
                                   env=referee_env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=15)
    seat = int(side == "away")
    return {"status": replay["reason"], "seed": seed, "side": side, "repeat": repeat, "job": name,
            "result": str(out / "result.json"), "score_home_away": replay["score"], "a_xgd": replay["xgd"],
            "goals_a": replay["score"][seat], "goals_b": replay["score"][1-seat],
            "versions_a": replay["versions"][seat], "harbor": trial}
