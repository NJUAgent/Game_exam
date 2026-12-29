"""Check the native score and end-of-deck accounting."""
import json
import re
import subprocess

from instance_schema import SETUPS


def validate_metrics(final, instance):
    initial = SETUPS[instance["family"]][3]
    metrics = final["metrics"]
    points, remaining = metrics["native_points"], metrics["remaining_tiles"]
    if (type(points) is not int or points < 0 or type(remaining) is not int
            or not 0 <= remaining <= initial or initial - remaining > final["steps"]
            or (initial == remaining and points)
            or final["return"] != points
            or final["success"] != (remaining == 0)
            or final["terminated"] != (remaining == 0) or final["truncated"]):
        raise ValueError("inconsistent Tessel native score or tile accounting")

    actions = metrics["actions"]
    if (not isinstance(actions, list) or len(actions) != final["steps"]
            or any(not isinstance(a, str) or not re.fullmatch(r"CYCLE|PLACE [0-2] [0-9]{1,4} [0-5]", a)
                   for a in actions)):
        raise ValueError("invalid Tessel replay")
    atlas, colors, seed, _ = SETUPS[instance["family"]]
    settings = json.dumps({"atlas": atlas, "colors": colors, "seed": seed})
    replay = subprocess.run(["node", "/srv/native/bridge.mjs", settings], text=True, timeout=20,
                            input="".join(a + "\n" for a in actions), capture_output=True, check=True)
    states = [json.loads(line) for line in replay.stdout.splitlines()]
    if (len(states) != len(actions) + 1 or states[0]["hash"] != instance["initial_state_sha256"]
            or any(s["remaining_tiles"] == 0 for s in states[:-1])
            or (states[-1]["points"], states[-1]["remaining_tiles"]) != (points, remaining)):
        raise ValueError("native Tessel replay differs from final score")
