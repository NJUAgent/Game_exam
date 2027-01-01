"""The two study conditions share the official JSON player observation."""
PROFILE = "player-rgb-v1"
MODES = ("text", "image")


def window(state):
    return 4, 1  # three previous player observations and actions


def fields(state, spec, memory):
    return {"player": state["observation"]["player"]}
