"""Recheck the frozen map slots with the original native survey."""
import json
import re
from statistics import quantiles
import subprocess

from pathlib import Path
from instance_schema import OPENINGS, RUNTIME_IMAGE


def choose_maps(dev, candidates):
    if len(dev) != 100:
        raise ValueError("Expected 100 calibration maps")
    low, _, high = quantiles(dev, n=4, method="inclusive")
    if low >= high:
        raise ValueError("No separation between density groups")
    pools = {"O2": [], "O3": []}
    for seed, distance in candidates:
        key = "O2" if distance <= low else "O3" if distance >= high else None
        if key and len(pools[key]) < 5:
            pools[key].append(seed)
        if all(len(pool) == 5 for pool in pools.values()):
            return dict(pools, thresholds=[low, high])
    raise ValueError("Insufficient qualifying OpenTTD maps")


def survey(root, tag):
    dest = root / "jobs/prepared" / ("openttd-survey-" + tag.split(":")[-1] + ".json")
    dest.parent.mkdir(parents=True, exist_ok=True)
    measured = json.loads(dest.read_text()) if dest.exists() else {}

    def distance(seed):
        if str(seed) not in measured:
            log = subprocess.check_output(["docker", "run", "--rm", "--network", "none", tag, "python",
                                           "/opt/openttd/adapter.py", "survey", str(seed)], text=True, timeout=420)
            marker, = re.findall(r"^TOWNS (.+)$", log, re.MULTILINE)
            measured[str(seed)] = json.loads(marker)
            dest.write_text(json.dumps(measured))
        return measured[str(seed)]["distance"]

    pools = choose_maps([distance(i) for i in range(1001, 1101)],
                       ((i, distance(i)) for i in range(2001, 3001)))
    pools["fingerprints"] = {k: v["sha256"] for k,v in measured.items()}
    return pools


if __name__ == "__main__":
    pools = survey(Path(__file__).resolve().parents[3], RUNTIME_IMAGE)
    for family in ("O2", "O3"):
        actual = [[seed, pools["fingerprints"][str(seed)]] for seed in pools[family]]
        if actual != OPENINGS[family]:
            raise ValueError(f"{family} survey differs from the exam")
        print(family, pools[family])
