"""One native command per decision. Never carry private scratch state across stops."""
PROFILE = "solo-tools-v1"
MODES = ("text",)


def window(state):
    return 41, 1


def context(spec):
    return {"rules": spec["rules"], "tools": spec["tools"]}


def reset(state, memory):
    stop = state["observation"]["packet"]["stop_id"]
    changed = stop != memory.get("stop")
    memory["stop"] = stop
    return changed


def fields(state, spec, memory):
    obs = state["observation"]
    return {"packet": obs["packet"], "reply": obs["reply"]}


def history_message(fields):
    return {"reply": fields["reply"]}
