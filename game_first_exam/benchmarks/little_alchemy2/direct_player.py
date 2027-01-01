"""Lossless player inventory and the history of submitted combinations."""
PROFILE = "experiment-inventory-v1"
MODES = ("text",)


def window(state):
    return 1, 1


def remember(action, memory):
    memory.setdefault("pairs", []).append(action)


def fields(state, spec, memory):
    obs = state["observation"]
    return {"targets": spec["targets"], "inventory": obs["inventory"],
            "attempts": obs["attempts"], "last": obs["last"], "tried": memory.get("pairs", [])}
