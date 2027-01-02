"""Installed text-only controller for one FLE Lab-play session.

Model replies are data. Only the isolated game engine executes admitted source.
"""
from collections import deque
from hashlib import sha256
import json
from pathlib import Path
import re
import signal
import sys
import time

from agents.common.model import ModelError, ModelTimeout, predict


def program(text):
    match = re.fullmatch(r"```python[ \t]*\r?\n(.+?)\r?\n```", text.strip(), re.DOTALL)
    if not match or "```" in match[1] or not match[1].strip():
        return None
    return match[1]


def encode(value):
    return json.dumps(value, ensure_ascii=False, separators=(",", ":"), allow_nan=False)


def excerpt(text, size):
    if len(text) <= size:
        return text
    half = size // 2
    return text[:half] + f"\n[… {len(text) - size} characters omitted …]\n" + text[-half:]


def view(state):
    obs = state["observation"]
    # Keep the technology summary deterministic. Details remain queryable in FLE.
    research = obs.get("research", {})
    tech = research.get("technologies", [])
    return dict(inventory=obs.get("inventory"), character_positions=obs.get("character_positions"),
                entities=obs.get("entities", [])[:80], entity_count=len(obs.get("entities", [])),
                researched=sorted(t["name"] for t in tech if t["researched"]),
                current_research=research.get("current_research"), progress=research.get("research_progress"),
                research_queue=research.get("research_queue"), flows=obs.get("flows"))


def request(model, messages, *, timeout, max_tokens):
    # The HTTP socket timeout alone does not bound a slowly arriving response.
    def expire(*_):
        raise ModelTimeout("FLE model decision timed out")

    previous = signal.signal(signal.SIGALRM, expire)
    try:
        signal.setitimer(signal.ITIMER_REAL, timeout)
        return predict(model, messages, timeout=timeout, max_tokens=max_tokens)
    finally:
        signal.setitimer(signal.ITIMER_REAL, 0)
        signal.signal(signal.SIGALRM, previous)


def play(game, cfg, logs, *, decide=request):
    spec = game.spec()
    if (cfg["input_mode"] != "text" or cfg["profile"] != "lab-play-text"
            or spec["observation_profile"] != cfg["profile"] or spec["protocol"] != "game-standard/2.2"
            or spec["reset_budget"] != 0 or spec["max_steps"] != 64 or spec["execution_timeout_s"] != 120):
        raise ValueError("Wrong Factorio session")
    instruction = cfg["instruction"] + "\n\nNative tool reference\n" + spec["system_prompt"]
    logs.mkdir(parents=True, exist_ok=True)
    instruction += (
        "\nThe following REPL restrictions take precedence over native examples. Use assignments, "
        "conditionals, for loops and try/except. No function or class definitions, comprehensions, "
        "while loops, imports, files, or private attributes. Use get_prototype_recipe to inspect recipes, "
        "get_research_progress to check research and set_research to select an available technology. "
        "A technology may still require prerequisites. For example, print(inspect_inventory()). "
        "Allowed data attributes: amount, bounding_box, center, connection_points, direction, "
        "drop_position, energy, fuel, health, height, id, ingredients, input_position, inventory, "
        "left_top, name, output_position, pickup_position, position, products, prototype, recipe, "
        "right_bottom, status, width, x, y. Data methods: append, get, items, keys, values."
    )
    history = deque(maxlen=8)
    feedback = None
    step = 0
    with (logs / "direct.jsonl").open("x", encoding="utf-8", buffering=1) as stream:
        def event(name, **fields):
            print(encode(dict(event=name, **fields)), file=stream)

        first = game.observe()
        options = first["observation"].get("research", {}).get("technologies", [])
        prerequisites = {t["name"]: t.get("prerequisites", []) for t in options if t["enabled"]}
        instruction += "\nPublic technology prerequisites\n" + encode(prerequisites)
        event("start", **{**cfg, "instruction": instruction, "max_decisions": 64})
        reason = "decision_limit"
        for n in range(1, 65):
            state = first if n == 1 else game.observe()
            if state["step"] != step or state.get("fault"):
                raise RuntimeError("Unconfirmed FLE state")
            if state["done"] or state["time_left_s"] <= 0:
                reason = state.get("reason", "time_limit")
                break
            deadline = time.monotonic() + state["time_left_s"]
            prompt = encode(dict(step=step, decisions_remaining=65 - n, steps_remaining=64 - step,
                                 time_left_s=round(state["time_left_s"], 3), observation=view(state),
                                 previous_reply=feedback, recent_submissions=list(history)))
            now = time.monotonic()
            if now >= deadline:
                reason = "time_limit"
                break
            try:
                response = decide(cfg["model_name"], [{"role": "system", "content": instruction},
                                                      {"role": "user", "content": prompt}],
                                  timeout=min(120, cfg["timeout"], deadline - now),
                                  max_tokens=min(4096, cfg["max_tokens"]))
            except ModelTimeout:
                if time.monotonic() >= deadline:
                    reason = "time_limit"
                    break
                event("end", reason="model_error", step=step)
                raise
            except ModelError:
                event("end", reason="model_error", step=step)
                raise
            rid = f"decision-{n}"
            text = response["text"].strip() if response["finish_reason"] == "stop" else ""
            code = program(text)
            digest = sha256(code.encode()).hexdigest() if code else None
            event("decision", step=step, request_id=rid, prompt=prompt, image=None, action=digest,
                  latency_ms=round((time.monotonic() - now) * 1000, 2), **response)
            if time.monotonic() >= deadline:
                reason = "time_limit"
                break
            if text == "FINISH":
                reason = "agent_finished"
                break
            if code is None:
                feedback = "Expected exactly one complete fenced python block or FINISH."
            else:
                try:
                    # An action admitted just before cutoff may still be in
                    # flight at hand-in. Leave it to the sealed native receipt.
                    game.request_timeout = min(360, max(0.001, deadline - time.monotonic()))
                    reply = game.step(code, expected_step=step, request_id=rid)
                except TimeoutError:
                    if time.monotonic() < deadline:
                        raise
                    reason = "time_limit"
                    break
                except ValueError as exc:
                    status = game.status()
                    if status["step"] != step or status.get("fault"):
                        raise RuntimeError("Ambiguous submission") from exc
                    if status["done"]:
                        reason = status["reason"]
                        break
                    feedback = excerpt(str(exc), 1500)
                else:
                    if reply.get("fault") or reply["step"] != step + 1:
                        raise RuntimeError("Unconfirmed FLE receipt")
                    step += 1
                    event("accepted", request_id=rid, step=step, done=reply["done"])
                    feedback = {k: reply.get(k) for k in ("error_occurred", "reward", "native_goal")}
                    result = str(reply.get("result", ""))
                    feedback["result"] = excerpt(result, 8000)
                    history.append(dict(step=step, code=excerpt(code, 3500), result=excerpt(result, 700)))
                    if reply["done"]:
                        reason = reply["reason"]
                        break
                    continue
            history.append(dict(decision=n, rejected=excerpt(response["text"], 700), error=feedback))
            event("rejected", request_id=rid, step=step, reason=feedback)
        event("end", reason=reason, step=step)


if __name__ == "__main__":
    sys.path.append("/app")
    from fle_client import game_client
    try:
        play(game_client(), json.loads(Path(sys.argv[1]).read_bytes()), Path(sys.argv[2]))
    except ModelError as exc:
        sys.exit(f"Direct model error: {exc}")
