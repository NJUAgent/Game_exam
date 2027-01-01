"""Public interactive fiction. Keep IDs earned in this episode only."""
PROFILE = "native-text-choices"
MODES = ("text",)


def window(state):
    return 7, 1


def fields(state, spec, memory):
    obs = state["observation"]
    earned = memory.setdefault("earned", set())
    earned.update(obs["new_achievements"])
    return {"text": obs["text"], "choices": list(enumerate(obs["choices"])),
            "points": obs["points"], "new_achievements": obs["new_achievements"],
            "earned": sorted(earned)}
