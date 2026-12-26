"""Restricted main-container side of the optional external screen controller."""
from collections import deque
import hashlib
import json
from pathlib import Path
import struct
import sys
import time
import uuid

if __package__:
    from .tools import Screen
else:  # Standalone controller copied into the main container.
    from tools import Screen


def serve(game, profile, operator, logs: Path, commands, send):
    spec = game.spec()
    canvas = spec.get("canvas")
    if (spec["protocol"] != "game-standard/2.2" or spec["timing"] != "native-wall-clock"
            or spec["observation_profile"] != profile or spec["capabilities"]["images"] is not True
            or spec["capabilities"]["action_mode"] != "text" or not isinstance(canvas, list)
            or len(canvas) != 2 or any(type(n) is not int or not 0 < n <= 4096 for n in canvas)):
        raise ValueError("Unsupported viewer canvas")
    screen = Screen(game, canvas=canvas)
    (logs / "screens").mkdir(exist_ok=True, parents=True)
    frames = deque(maxlen=16)  # Keep the displayed frame while one refresh is in flight.
    with (logs / "viewer.jsonl").open("x", encoding="utf-8", buffering=1) as log:
        def record(event, **fields):
            print(json.dumps(dict(event=event, **fields), allow_nan=False), file=log)

        record("start", canvas=canvas, profile=profile, operator=operator)
        state = screen.observe()
        index = 0
        while True:
            if state["done"] or state["time_left_s"] <= 0:
                reason = "game_done" if state["done"] else "time_limit"
                break
            png = screen.screenshot(state)
            if png[12:16] != b"IHDR" or struct.unpack(">II", png[16:24]) != tuple(canvas):
                raise ValueError("Canvas size mismatch")
            frames.append((index, png))
            send(dict(frame=index, canvas=canvas, step=state["step"], left=state["time_left_s"],
                      remaining=state["steps_remaining"], png=state["observation"]["image_png_base64"]))
            line = commands.readline(4097)
            if not line or len(line) > 4096 or not line.endswith(b"\n"):
                raise RuntimeError("Window disconnected or malformed input")
            cmd = json.loads(line)
            index += 1
            if cmd == {"finish": True}:
                reason = "operator_finished"
                break
            if cmd == {"observe": True}:
                step = state["step"]
                state = screen.observe()
                if state["step"] != step:
                    raise RuntimeError("Unexpected input from another controller")
                continue
            if (not isinstance(cmd, dict) or cmd.keys() != {"frame", "action"}
                    or type(cmd["frame"]) is not int or not frames[0][0] <= cmd["frame"] <= frames[-1][0]):
                raise ValueError("Invalid or expired display frame")
            seen = frames[cmd["frame"] - frames[0][0]][1]
            step = state["step"] + 1
            image = f"screens/{step:06}.png"
            (logs / image).write_bytes(seen)
            rid = str(uuid.uuid4())
            before = time.monotonic()
            state = screen.act(cmd["action"], state, request_id=rid)
            latency = (time.monotonic() - before) * 1000
            if state["step"] != step:
                raise RuntimeError("Unconfirmed game input")
            record("action", request_id=rid, step=step, action=cmd["action"], frame=cmd["frame"],
                   latency_ms=round(latency, 2), image=image, sha256=hashlib.sha256(seen).hexdigest())
        summary = dict(reason=reason, frames=index, steps=state["step"])
        record("end", **summary)
        send({"end": summary})


if __name__ == "__main__":
    from game_client import GameClient
    serve(GameClient(startup_timeout=120), sys.argv[1], sys.argv[2], Path(sys.argv[3]),
          sys.stdin.buffer, lambda packet: print(json.dumps(packet), flush=True))
