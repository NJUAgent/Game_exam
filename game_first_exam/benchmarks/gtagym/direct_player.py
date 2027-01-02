"""Official screenshot-reply window. The task instruction persists in the system message."""
PROFILE = "gtavbench-rgb-v1"
MODES = ("image",)
STARTUP = 720
REQUEST = 330
KEEP_IMAGES = True
RETRY_SUBMIT = True


def window(state):
    # Image tasks last at most 20 actions. 3D tasks retain ten pairs including current.
    return (21, 1) if state["step"] + state["steps_remaining"] == 20 else (10, 5)


def fields(state, spec, memory):
    public = state["observation"]
    return {"accepted": public["accepted"], "outcome": public["outcome"]}
