"""Render an optional city demo from sealed simulator evidence, outside the agent clock."""

import argparse
import base64
from contextlib import closing
import json
from pathlib import Path
import subprocess
import tempfile

from adapter import Adapter
from server import digest


def replay(instance, data):
    """Verify every step before publishing derived artifacts. Never write to game evidence."""
    import numpy as np

    final = json.loads((data / "final.json").read_text())
    binding = digest(instance)
    if (
        not final["result_valid"]
        or not final["finalized"]
        or final["instance_sha256"] != binding
        or final["initial_state_sha256"] != instance["initial_state_sha256"]
        or not 0 <= final["steps"] <= instance["max_steps"]
    ):
        raise ValueError("invalid or mismatched final evidence")

    states = []
    with closing(Adapter(instance)) as engine, (data / "episode.jsonl").open() as trace:

        def snapshot(command):
            state = engine.state
            stats = state["stats"]
            states.append(
                dict(
                    cmd=command,
                    fb=state["feedback"],
                    month=engine.months,
                    year=stats["year"],
                    m=stats["month"] + 1,
                    tax=stats["budget"]["taxRate"],
                    population=stats["population"],
                    funds=stats["funds"],
                    score=stats["score"],
                    grid=np.frombuffer(base64.b64decode(state["map"]), dtype="<u2").reshape(100, 120),
                )
            )

        if (
            json.loads(next(trace)) != {"event": "start", "instance_sha256": binding}
            or engine.fingerprint() != instance["initial_state_sha256"]
        ):
            raise ValueError("initial state mismatch")
        snapshot("observe")
        rejected = 0
        for line in trace:
            event = json.loads(line)
            if event["event"] == "request_rejected":
                rejected += 1
                continue
            if event["event"] == "final":
                if event != dict(final, event="final") or next(trace, None) is not None:
                    raise ValueError("inconsistent final event")
                break
            if event["event"] != "step" or event["step"] != len(states) or len(states) > final["steps"]:
                raise ValueError("invalid step sequence")
            transition = engine.step(event["action"])
            if transition.reward != event["reward"] or engine.fingerprint() != event["state_sha256"]:
                raise ValueError(f"state mismatch at step {len(states)}")
            snapshot(event["action"])
        else:
            raise ValueError("missing final event")
        if (
            len(states) != final["steps"] + 1
            or final["metrics"] != engine.metrics()
            or rejected != final["invalid_actions"]
        ):
            raise ValueError("replay disagrees with sealed result")
    return states, final


def duration(state, last):
    if last or state["fb"].get("failed") or state["fb"].get("success") is False:
        return 6
    return {"batch": 5, "advance": 3}.get(state["cmd"].split()[0], 4)


def encode(states, instance, final, target):
    import imageio_ffmpeg
    from demo_view import View

    view = View(states, instance, final)
    video = target / "replay.slow.mp4"
    # One frame per second keeps repeated stills cheap even for 1024 commands.
    command = [
        imageio_ffmpeg.get_ffmpeg_exe(),
        "-loglevel",
        "error",
        "-y",
        "-f",
        "rawvideo",
        "-pix_fmt",
        "rgb24",
        "-video_size",
        "1920x1080",
        "-framerate",
        "1",
        "-i",
        "pipe:0",
        "-pix_fmt",
        "yuv420p",
        "-c:v",
        "libx264",
        "-threads",
        "2",
        "-preset",
        "veryfast",
        "-crf",
        "18",
        "-g",
        "12",
        "-movflags",
        "+faststart",
        str(video),
    ]
    timeline = []
    seconds = 0
    with subprocess.Popen(command, stdin=subprocess.PIPE) as process:
        try:
            for i, state in enumerate(states):
                last = i == len(states) - 1
                frame = view.render(i)
                if last:
                    frame.save(target / "poster.png")
                hold = duration(state, last)
                timeline.append(
                    dict(
                        step=i,
                        start_s=seconds,
                        duration_s=hold,
                        command=state["cmd"],
                        year=state["year"],
                        month=state["m"],
                        elapsed_months=state["month"],
                        population=state["population"],
                        funds=state["funds"],
                        city_score=state["score"],
                    )
                )
                data = frame.tobytes()
                for _ in range(hold):
                    process.stdin.write(data)
                seconds += hold
        finally:
            process.stdin.close()
        if process.wait() != 0:
            raise RuntimeError("demo encoder failed")
    if imageio_ffmpeg.count_frames_and_secs(str(video))[0] != seconds:
        raise ValueError("incomplete video")
    return dict(
        status="ok",
        family=instance["family"],
        video=video.name,
        poster="poster.png",
        duration_s=seconds,
        reason=final["reason"],
        completed=final["metrics"]["horizon_completed"],
        bankrupt=final["metrics"]["bankrupt"],
        timeline=timeline,
    )


def generate(instance, data, output):
    """A failed render only creates an error manifest. Never include logs or credentials."""
    output.mkdir(parents=True, exist_ok=True)
    manifest = output / "demo.json"
    if manifest.exists():
        raise FileExistsError("choose an unused demo directory")
    try:
        states, final = replay(instance, data)
        with tempfile.TemporaryDirectory(dir=output.parent) as tmp:
            info = encode(states, instance, final, Path(tmp))
            for field in ("video", "poster"):
                (Path(tmp) / info[field]).replace(output / info[field])
    except Exception as exc:  # The grade and original recording remain authoritative.
        info = dict(status="error", error=type(exc).__name__, message=str(exc)[:180])
    manifest.write_text(json.dumps(info, indent=2, ensure_ascii=False) + "\n")
    return info


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--instance", type=Path, default=Path("/srv/instance.json"))
    parser.add_argument("--data", type=Path, default=Path("/data"))
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    result = generate(json.loads(args.instance.read_text()), args.data, args.output or args.data / "demo")
    if result["status"] != "ok":
        print(result)
        raise SystemExit(1)
