"""Check an already built shared SpaceChem main image. Pass its tag as the sole argument."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess

ROOT = Path(__file__).resolve().parents[4] / "game_first_exam"
CHECK = """
import ast
import hashlib
import importlib.util
import os
from pathlib import Path

import spacechem_client

manual = Path("/app/manual.md")
assert os.access(manual, os.R_OK)
assert hashlib.sha256(manual.read_bytes()).hexdigest() == expected_hash
for path in ("/tests", "/solution", "/data/final.json", "/srv/instance.json", "/app/instance.json"):
    assert not Path(path).exists(), path
for module in ("schem", "metric_rules", "scoring", "simulation", "adapter"):
    assert importlib.util.find_spec(module) is None, module
for level, digest, example in examples:
    tree = ast.parse(example)
    assert not any(getattr(node, "attr", None) in ("simulate", "step", "act") for node in ast.walk(tree))
    print(level, digest, "OK")
"""


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("image")
    args = parser.parse_args()
    tasks = sorted((ROOT / "tasks/spacechem").glob("*-standard"))
    assert len(tasks) == 55
    assert len({(task / "environment/Dockerfile").read_bytes() for task in tasks}) == 1
    examples = []
    for task in tasks:
        doc = (task / "instruction.md").read_text()
        level = json.loads((task / "tests/instance.json").read_text())["env_id"]
        example = doc.split("```python\n")[1].split("```")[0]
        examples.append((level, (task / "DIGEST").read_text().strip(), example))
    digest = hashlib.sha256((ROOT / "benchmarks/spacechem/manual.md").read_bytes()).hexdigest()
    program = f"examples = {examples!r}\nexpected_hash = {digest!r}\n" + CHECK
    subprocess.run(["docker", "run", "--rm", "--network", "none", "-i", args.image, "python", "-"],
                   input=program, text=True, check=True)


if __name__ == "__main__":
    main()
