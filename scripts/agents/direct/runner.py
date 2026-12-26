"""Frozen controller copied to /app/output/gen.py. Only uses the public Python client."""
import base64
import json
from pathlib import Path
import sys
import time
import uuid

from agents.common.model import ModelError, ModelTimeout, predict


def action_names(spec: dict) -> list[str]:
    schema = spec["action_schema"]
    names = schema.get("enum")
    if (schema.get("type") != "string" or not isinstance(names, list) or not names
            or any(not isinstance(a, str) or not a.strip() for a in names)):
        raise ValueError("expected a nonempty list of game actions")
    return names


def encode_observation(state, mode, actions, previous_action):
    inputs = {k: state[k] for k in ("step", "steps_remaining", "time_left_s")}
    inputs.update(actions=actions, previous_action=previous_action)
    obs = state["observation"]
    image = None
    if mode == "text":
        from benchmark_observation import text_fields
        inputs.update(text_fields(obs))
    else:
        image = base64.b64decode(obs["image_png_base64"], validate=True)
        if not image.startswith(b"\x89PNG\r\n\x1a\n"):
            raise ValueError("expected a PNG observation")
    return json.dumps(inputs, ensure_ascii=False, separators=(",", ":"), allow_nan=False), image


def messages(instruction: str, prompt: str, image: bytes | None) -> list[dict]:
    content = prompt
    if image is not None:
        url = "data:image/png;base64," + base64.b64encode(image).decode("ascii")
        content = [{"type": "text", "text": prompt}, {"type": "image_url", "image_url": {"url": url}}]
    return [{"role": "system", "content": instruction}, {"role": "user", "content": content}]


def play(game, cfg: dict, logs: Path, *, decide=predict):
    spec = game.spec()
    profile, mode = spec["observation_profile"], cfg["input_mode"]
    if (mode not in {"text", "image"} or spec["protocol"] != "game-standard/2.2" or spec["timing"] != "action-stepped"
            or profile != cfg["profile"] or spec["capabilities"]["action_mode"] != "enum"
            or spec["capabilities"]["images"] is not (mode == "image")):
        raise ValueError("incompatible direct game interface")
    actions = action_names(spec)
    logs.mkdir(parents=True, exist_ok=True)
    if mode == "image":
        (logs / "screens").mkdir(exist_ok=True)
    with (logs / "direct.jsonl").open("x", encoding="utf-8", buffering=1) as stream:
        def event(name, **fields):
            print(json.dumps(dict(event=name, **fields), ensure_ascii=False, allow_nan=False), file=stream)

        event("start", **cfg)
        state = game.observe()
        previous = None
        while not state["done"]:
            step = state["step"]
            deadline = time.monotonic() + state["time_left_s"]
            if state["time_left_s"] <= 0:
                event("end", reason="time_limit", step=step)
                return
            prompt, png = encode_observation(state, mode, actions, previous)
            image = None
            if png is not None:
                image = f"screens/{step:06d}.png"
                (logs / image).write_bytes(png)
            request_id = str(uuid.uuid4())
            start = time.monotonic()
            remaining = deadline - start
            if remaining <= 0:
                event("end", reason="time_limit", step=step)
                return
            try:
                response = decide(cfg["model_name"], messages(cfg["instruction"], prompt, png),
                                  timeout=min(remaining, cfg["timeout"]), max_tokens=cfg["max_tokens"])
            except ModelError as exc:
                if isinstance(exc, ModelTimeout) and time.monotonic() >= deadline:
                    event("end", reason="time_limit", step=step)
                    return
                event("end", reason="model_error", error=str(exc), step=step)
                raise
            elapsed = time.monotonic() - start
            reply = response["text"].strip()
            action = reply if response["finish_reason"] == "stop" and reply in actions else None
            event("decision", step=step, request_id=request_id, prompt=prompt, image=image,
                  latency_ms=round(elapsed * 1000, 2), action=action, **response)
            if action is None:
                event("end", reason="invalid_action", step=step)
                return
            if time.monotonic() >= deadline:
                event("end", reason="time_limit", step=step)
                return
            # The server owns turn order, budgets and the idempotency key.
            state = game.step(action, expected_step=step, request_id=request_id)
            if state["step"] != step + 1:
                raise RuntimeError("unexpected game step")
            event("accepted", step=state["step"], request_id=request_id, done=state["done"])
            previous = action
        event("end", reason="game_done", step=state["step"])


if __name__ == "__main__":
    from game_client import GameClient
    try:
        play(GameClient(startup_timeout=120), json.loads(Path(sys.argv[1]).read_text()), Path(sys.argv[2]))
    except ModelError as exc:
        sys.exit(f"Direct model error: {exc}")
    except Exception as exc:
        sys.exit(f"Direct controller error: {type(exc).__name__}: {exc}")
