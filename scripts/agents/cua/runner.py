"""Example policy. Only public screenshots and the controller's own history reach the model."""
import base64
import hashlib
import json
from pathlib import Path
import struct
import sys
import time
import uuid

from agents.common.model import ModelError, ModelTimeout, predict
from agents.cua.tools import Screen, validate_action


def _unique(fields):
    obj = dict(fields)
    if len(obj) != len(fields):
        raise ValueError("duplicate action field")
    return obj


def parse_action(response, canvas):
    if response["finish_reason"] != "stop":
        raise ValueError("incomplete response")
    action = json.loads(response["text"], object_pairs_hook=_unique)
    if action == {"type": "finish"}:
        return None  # Stop this controller. Never send a synthetic action to the game.
    return validate_action(action, *canvas)


def messages(instruction, prompt, png):
    image = "data:image/png;base64," + base64.b64encode(png).decode("ascii")
    return [{"role": "system", "content": instruction},
            {"role": "user", "content": [{"type": "text", "text": prompt},
                                         {"type": "image_url", "image_url": {"url": image}}]}]


def screen_feedback(history, frame_hash, remaining, error):
    """Only report visible recurrences. Repeated input can be necessary to exit a dialog."""
    notes = [error] if error else []
    seen = [a for frame, a in history if frame == frame_hash]
    if seen:
        notes.append(f"You saw this exact screen earlier and tried {json.dumps(seen[-1])}. "
                     "Check for a loop, read any displayed requirements, and change approach if stuck.")
    if len(history) >= 3 and remaining <= 3:
        notes.append("Your session is ending. Leave the game on a stable gameplay screen. "
                     "Close open messages or menus where possible, then finish. Do not start another interaction.")
    return " ".join(notes) or None


def play(game, cfg, logs: Path, *, decide=predict):
    spec = game.spec()
    canvas = spec.get("canvas")
    if (spec["protocol"] != "game-standard/2.2" or spec["timing"] != "native-wall-clock"
            or spec["observation_profile"] != cfg["profile"]
            or spec["capabilities"]["images"] is not True or spec["capabilities"]["action_mode"] != "text"
            or not isinstance(canvas, list) or len(canvas) != 2 or any(type(n) is not int or n <= 0 for n in canvas)):
        raise ValueError("incompatible canvas interface")
    screen = Screen(game, canvas=canvas)
    (logs / "screens").mkdir(parents=True, exist_ok=True)
    with (logs / "cua.jsonl").open("x", encoding="utf-8", buffering=1) as stream:
        def event(name, **fields):
            print(json.dumps(dict(event=name, **fields), ensure_ascii=False, allow_nan=False), file=stream)

        event("start", **cfg)
        history = []
        feedback = None
        state = screen.observe()
        for index in range(cfg["max_decisions"]):
            step = state["step"]
            deadline = time.monotonic() + state["time_left_s"]
            if state["done"] or state["time_left_s"] <= 0:
                return event("end", reason="game_done" if state["done"] else "time_limit", step=step)
            png = screen.screenshot(state)
            if png[12:16] != b"IHDR" or struct.unpack(">II", png[16:24]) != tuple(canvas):
                raise ValueError("screenshot and canvas dimensions differ")
            image = f"screens/{index:06d}.png"
            (logs / image).write_bytes(png)
            frame_hash = hashlib.sha256(png).digest()
            remaining = cfg["max_decisions"] - index
            prompt = json.dumps(dict(step=step, time_left_s=round(state["time_left_s"], 2),
                                     steps_remaining=state["steps_remaining"], canvas=canvas,
                                     decisions_left=remaining, recent_actions=[a for _, a in history],
                                     feedback=screen_feedback(history, frame_hash, remaining, feedback)),
                                separators=(",", ":"))
            inputs = messages(cfg["instruction"], prompt, png)
            rid = str(uuid.uuid4())
            start = time.monotonic()
            if start >= deadline:
                return event("end", reason="time_limit", step=step)
            try:
                response = decide(cfg["model_name"], inputs, timeout=min(deadline - start, cfg["timeout"]),
                                  max_tokens=cfg["max_tokens"])
            except ModelError as exc:
                if isinstance(exc, ModelTimeout) and time.monotonic() >= deadline:
                    return event("end", reason="time_limit", step=step)
                event("end", reason="model_error", step=step)
                raise
            elapsed = time.monotonic() - start
            feedback = None
            try:
                action = parse_action(response, canvas)
            except (ValueError, RecursionError):
                action = None
                feedback = "Last reply was invalid. No input was sent. Return one valid JSON object."
            wire = json.dumps(action, separators=(",", ":"), allow_nan=False) if action else None
            event("decision", step=step, request_id=rid, prompt=prompt, image=image, action=wire,
                  latency_ms=round(elapsed * 1000, 2), **response)
            if time.monotonic() >= deadline:
                return event("end", reason="time_limit", step=step)
            if feedback:
                state = screen.observe()
                continue
            if action is None:
                return event("end", reason="agent_finished", step=step)
            state = screen.act(action, state, request_id=rid)
            if state["step"] != step + 1:
                raise RuntimeError("unexpected game step")
            event("accepted", step=state["step"], request_id=rid, done=state["done"])
            history.append((frame_hash, action))
            history = history[-6:]
            if state["done"]:
                return event("end", reason="game_done", step=state["step"])
            # Native Flash keeps animating after input. Sample again after the UI settles.
            if index + 1 < cfg["max_decisions"] and state["time_left_s"] > 0.75:
                time.sleep(0.75)
                state = screen.observe()
        event("end", reason="decision_limit", step=state["step"])


if __name__ == "__main__":
    from game_client import GameClient
    try:
        play(GameClient(startup_timeout=120), json.loads(Path(sys.argv[1]).read_text()), Path(sys.argv[2]))
    except ModelError as exc:
        sys.exit(f"CUA model error: {exc}")
    except Exception as exc:
        sys.exit(f"CUA controller error: {type(exc).__name__}: {exc}")
