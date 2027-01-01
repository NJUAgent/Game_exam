"""Single-player model loop for registered, non-enum player interfaces.

Installed with one reviewed game_player.py and the common model transport. No
engine, verifier, task file, shell or model-generated program is loaded here.
"""
import base64
from collections import deque
from http.client import IncompleteRead
import json
from pathlib import Path
import re
import sys
import time
from urllib.error import HTTPError, URLError
import uuid

from agents.common.model import ModelError, ModelTimeout, predict


def encode(value):
    return json.dumps(value, ensure_ascii=False, separators=(",", ":"), allow_nan=False)


def message(prompt, png):
    content = prompt
    if png is not None:
        url = "data:image/png;base64," + base64.b64encode(png).decode("ascii")
        content = [{"type": "text", "text": prompt}, {"type": "image_url", "image_url": {"url": url}}]
    return {"role": "user", "content": content}


def action_for(player, reply, spec, step, request_id):
    """Only validate syntax here. Native invalid moves and costs belong to the game."""
    if not reply or len(reply.splitlines()) != 1:
        return None
    try:
        if hasattr(player, "validate"):
            player.validate(reply)
        if "action_schema" in spec:
            rule = spec["action_schema"]
            if (len(reply) > rule["max_length"] or not re.fullmatch(rule["pattern"], reply)
                    or len(json.dumps(dict(action=reply, expected_step=step, request_id=request_id)).encode()) > 4096):
                return None
    except (ValueError, TypeError, KeyError, RecursionError):
        return None
    return reply


def play(game, player, cfg, logs, *, decide=predict):
    mode = cfg["input_mode"]
    if mode not in player.MODES or cfg.get("source_profile", cfg["profile"]) != player.PROFILE:
        raise ValueError("Incompatible direct player")
    spec = game.spec()
    startup_failed = False
    if not hasattr(player, "client"):
        if (not isinstance(spec, dict) or spec.get("protocol") != "game-standard/2.2"
                or spec.get("timing") != "action-stepped" or spec.get("observation_profile") != player.PROFILE):
            raise ValueError("Incompatible service")
        # Game.open seals a construction failure before an adapter can supply a
        # schema. Confirm the terminal state using only the public status endpoint.
        startup_failed = ("capabilities" not in spec and "action_schema" not in spec
                          and game.status() == {"step": 0, "done": True})
        if not startup_failed and (
            not isinstance(spec.get("capabilities"), dict) or spec["capabilities"].get("action_mode") != "text"
            or not isinstance(spec.get("action_schema"), dict) or spec["action_schema"].get("type") != "string"
        ):
            raise ValueError("Incompatible service")
    logs.mkdir(parents=True, exist_ok=True)
    if mode == "image":
        (logs / "screens").mkdir(exist_ok=True)
    with (logs / "direct.jsonl").open("x", encoding="utf-8", buffering=1) as stream:
        def event(name, **fields):
            print(encode(dict(event=name, **fields)), file=stream)

        if startup_failed:
            event("start", **cfg)
            event("end", reason="environment_error", step=0)
            return
        instruction = cfg["instruction"]
        if hasattr(player, "context"):
            instruction += "\n\n" + encode(player.context(spec))
        event("start", **{**cfg, "instruction": instruction})
        state = game.observe()
        memory = {}
        history = deque()
        while not state["done"]:
            step = state["step"]
            deadline = time.monotonic() + state["time_left_s"]
            if state.get("new_episode") or (hasattr(player, "reset") and player.reset(state, memory)):
                history.clear()
            # An environment can replace its conversation at a public boundary
            # (e.g. a fresh FM decision stop). Keep the current image in budget.
            limit, drop = player.window(state)
            if len(history) >= limit:
                for _ in range(min(drop, len(history))):
                    history.popleft()
            fields = player.fields(state, spec, memory)
            prompt = encode({"step": step, "steps_remaining": state.get("steps_remaining"),
                             "time_left_s": round(state["time_left_s"], 3), **fields})
            image = png = None
            if mode == "image":
                png = base64.b64decode(state["observation"]["image_png_base64"], validate=True)
                if not png.startswith(b"\x89PNG\r\n\x1a\n"):
                    raise ValueError("Invalid player camera")
                image = f"screens/{step:06d}.png"
                (logs / image).write_bytes(png)
            current = message(prompt, png)
            messages = [{"role": "system", "content": instruction}]
            for observation, action in history:
                messages.extend((observation, {"role": "assistant", "content": action}))
            messages.append(current)
            request_id = str(uuid.uuid4())
            start = time.monotonic()
            if start >= deadline:
                event("end", reason="time_limit", step=step)
                return
            # A callback deadline applies only to the current match. Reserve transport time.
            timeout = min(cfg["timeout"], deadline - start)
            if "reply_timeout_s" in state:
                timeout = min(timeout, max(0.05, state["reply_timeout_s"] - 1))
            try:
                response = decide(cfg["model_name"], messages, max_tokens=cfg["max_tokens"],
                                  timeout=timeout)
            except ModelError as exc:
                if isinstance(exc, ModelTimeout) and time.monotonic() >= deadline:
                    event("end", reason="time_limit", step=step)
                    return
                if not isinstance(exc, ModelTimeout) or "reply_timeout_s" not in state:
                    event("end", reason="model_error", step=step)
                    raise
                response = dict(text="", model=cfg["model_name"], finish_reason="timeout",
                                input_tokens=None, output_tokens=None, cache_tokens=None)
            reply = response["text"].strip()
            action = action_for(player, reply, spec, step, request_id) if response["finish_reason"] == "stop" else None
            if action is None and "reply_timeout_s" in state:
                action = "null"  # native invalid reply, no replacement action
            event("decision", step=step, request_id=request_id, prompt=prompt, image=image,
                  latency_ms=round((time.monotonic() - start) * 1000, 2), action=action, **response)
            if time.monotonic() >= deadline:
                event("end", reason="time_limit", step=step)
                return
            if action is None:
                event("end", reason="invalid_action", step=step)
                return
            if hasattr(player, "remember"):
                player.remember(action, memory)
            callback = {k: state[k] for k in ("match", "turn") if k in state}
            # Only opt-in standard services cache /submit by request ID. Never
            # generate a second decision or replay custom / real-time callbacks.
            retry = not hasattr(player, "client") and getattr(player, "RETRY_SUBMIT", False)
            attempts = 4 if retry else 1
            for attempt in range(attempts):
                try:
                    state = game.step(action, expected_step=step, request_id=request_id)
                    break
                except HTTPError:
                    raise
                except (ConnectionError, TimeoutError, URLError, IncompleteRead):
                    if attempt + 1 == attempts or time.monotonic() >= deadline:
                        raise
            if state.get("reply_accepted") is False:
                if state["step"] != step:
                    raise RuntimeError("Rejected decision advanced the counter")
                event("rejected", step=step, request_id=request_id, reason="late_or_stale", **callback)
                continue
            if state["step"] != step + 1:
                raise RuntimeError("Inconsistent decision counter")
            event("accepted", step=step + 1, request_id=request_id, done=state["done"], **callback)
            # Never log or retain model credentials, private engine state or extra tools.
            if hasattr(player, "history_message"):
                past = message(encode(player.history_message(fields)), None)
            else:
                past = current if getattr(player, "KEEP_IMAGES", False) else message(prompt, None)
            history.append((past, action))
        event("end", reason="game_done", step=state["step"])


def main():
    sys.path.append("/app")
    import game_player as player
    cfg = json.loads(Path(sys.argv[1]).read_text())
    if hasattr(player, "client"):
        game = player.client()
    else:
        from game_client import GameClient
        game = GameClient(startup_timeout=getattr(player, "STARTUP", 120),
                          request_timeout=getattr(player, "REQUEST", 75))
    try:
        play(game, player, cfg, Path(sys.argv[2]))
    finally:
        if hasattr(game, "close"):
            game.close()


if __name__ == "__main__":
    try:
        main()
    except ModelError as exc:
        sys.exit(f"Direct model error: {exc}")
    except Exception as exc:
        sys.exit(f"Direct controller error: {type(exc).__name__}: {exc}")
