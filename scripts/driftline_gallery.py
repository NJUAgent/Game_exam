"""Build deterministic cross-job comparisons from graded Driftline trials only."""

import argparse
import hashlib
import importlib.util
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

REPLAY = (
    Path(__file__).resolve().parents[1]
    / "game_first_exam/benchmarks/driftline/replay.py"
)


def groups(root):
    groups = {}
    for path in sorted(root.glob("*/driftline-*__*/result.json")):
        trial = path.parent
        data = trial / "artifacts/data"
        try:
            result = json.loads(path.read_text())
            agent = result["agent_info"]
            info = agent.get("model_info") or {}
            if agent["name"] in ("oracle", "nop") or not info.get("name"):
                continue
            verdict = json.loads((trial / "verifier/metrics.json").read_text())
            final = json.loads((data / "final.json").read_text())
            if (
                (result.get("exception_info") or {}).get("exception_type")
                not in (None, "AgentTimeoutError")
                or not verdict["result_valid"]
                or verdict["infra_error"]
                or not final["submission_sha256"]
                or final["metrics"] != verdict["native_metrics"]
                or final["benchmark"] != "driftline"
                or not (data / "road.json").is_file()
            ):
                continue
            # Agent-specific staged instructions can change the Harbor checksum.
            # Group only trials from the same source Exam and simulated instance.
            provenance = trial.parent / "game-provenance.json"
            source = result["task_checksum"]
            if provenance.exists():
                task = result["task_name"].rsplit("/", 1)[-1]
                record = json.loads(provenance.read_text())["instructions"][task]
                source = record["exam_digest"].removeprefix("sha256:")
            identity = (source, final["instance_sha256"])
            label = "/".join(x for x in (info.get("provider"), info["name"]) if x)
            if not all(isinstance(x, str) and len(x) == 64 for x in identity):
                continue
            entry = (result["started_at"], str(data), final["trajectory_sha256"])
            if not isinstance(entry[0], str):
                continue
            group = groups.setdefault(identity, {})
            # Earliest eligible trial per model. Never select based on score.
            if label not in group or entry < group[label]:
                group[label] = entry
        except (KeyError, OSError, ValueError, TypeError, AttributeError):
            continue
    return groups


def render_movie(html, output):
    # Optional host-side derivative. Never extend the verifier budget or edit trial records.
    if os.getenv("DRIFTLINE_VIDEO_3D", "auto") == "0":
        return
    if not importlib.util.find_spec("playwright") or not importlib.util.find_spec(
        "imageio_ffmpeg"
    ):
        return
    output.parent.mkdir(exist_ok=True, parents=True)
    if output.exists():
        return
    try:
        with tempfile.TemporaryDirectory(dir=output.parent) as temp:
            movie = Path(temp) / "race.mp4"
            subprocess.run(
                [
                    sys.executable,
                    str(REPLAY.parent / "viewer/convert.py"),
                    str(html),
                    str(movie),
                ],
                timeout=1800,
                check=True,
                stdout=subprocess.DEVNULL,
            )
            movie.rename(output)
    except (OSError, subprocess.SubprocessError) as exc:
        output.with_suffix(".error.txt").write_text(str(exc))


def render_movies(job):
    for path in job.glob("driftline-*__*/artifacts/data/index.html"):
        render_movie(path, job / "driftline-3d" / (path.parents[2].name + ".mp4"))


def gallery(root, current=None):
    for identity, entries in groups(root).items():
        if len(entries) < 2 or (
            current
            and not any(Path(v[1]).parents[2] == current for v in entries.values())
        ):
            continue
        names = sorted(entries)
        for i in range(0, len(names), 8):
            page = names[i : i + 8]
            if len(page) == 1:
                page.insert(0, names[0])
            manifest = {"condition": identity, "inputs": {k: entries[k] for k in page}}
            key = hashlib.sha256(
                json.dumps(manifest, sort_keys=True).encode()
            ).hexdigest()[:20]
            base = root / "driftline-comparisons"
            base.mkdir(exist_ok=True)
            dest = base / key
            if dest.exists():
                continue
            with tempfile.TemporaryDirectory(dir=base) as temp:
                out = Path(temp) / "compare"
                subprocess.run(
                    [
                        sys.executable,
                        str(REPLAY),
                        *[entries[n][1] for n in page],
                        "--out",
                        str(out),
                        "--names",
                        *page,
                    ],
                    check=True,
                    timeout=360,
                )
                (out / "manifest.json").write_text(json.dumps(manifest, indent=2))
                if not dest.exists():
                    out.rename(dest)
                    render_movie(dest / "index.html", dest / "3D.mp4")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("jobs", type=Path)
    args = parser.parse_args()
    gallery(args.jobs.resolve())
