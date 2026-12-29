"""Prepare an offline replay using the pinned upstream page and presenters."""
import argparse
import hashlib
import json
import re
import shutil
import tarfile
from io import BytesIO
from pathlib import Path
from urllib.request import urlopen

HERE = Path(__file__).resolve().parent
ARCHIVE = "https://codeload.github.com/magwo/elevatorsaga/tar.gz/e0c55bf8cf59243c32dc371b2cc7b2e3ec1664af"
SHA256 = "2c1519eb2f7baf03c8e08de469d75b579a792fa689ab47446ae81c0b4c4b58d9"


def export(instance_path, trace_path, output, archive_path=None):
    instance = json.loads(instance_path.read_bytes())
    if instance["benchmark"] != "elevator-saga":
        raise ValueError("expected an Elevator Saga instance")
    trace = [json.loads(line) for line in trace_path.read_text().splitlines()]
    final = trace[-1]
    fingerprint = hashlib.sha256(json.dumps(instance, sort_keys=True, separators=(",", ":")).encode()).hexdigest()
    if (trace[0]["event"] != "start" or final["event"] != "final" or not final["result_valid"]
            or trace[0]["instance_sha256"] != fingerprint or final["instance_sha256"] != fingerprint):
        raise ValueError("expected a valid, sealed trace matching the instance")
    steps = [event for event in trace if event["event"] == "step"]
    if [row["step"] for row in steps] != list(range(1, final["steps"] + 1)):
        raise ValueError("trace is missing applied commands")

    if archive_path is None:
        with urlopen(ARCHIVE, timeout=30) as upstream:
            archive = upstream.read()
    else:
        archive = archive_path.read_bytes()
    if hashlib.sha256(archive).hexdigest() != SHA256:
        raise ValueError("upstream archive digest mismatch")
    output.mkdir(parents=True, exist_ok=False)
    with tarfile.open(fileobj=BytesIO(archive), mode="r:gz") as source:
        source.extractall(output, filter="data")
        checkout = output / source.getmembers()[0].name

    page = (checkout / "index.html").read_text()
    page = re.sub(r"^.*(?:fonts\.googleapis\.com|libs/codemirror/|src=\"(?:fitness|app)\.js\").*\n", "", page, flags=re.M)
    page = re.sub(r"    <script>\s*\(function\(i,s,o,g,r,a,m\).*?</script>", "", page, flags=re.S)
    page = page.replace('    <script type="text/javascript" src="libs/lodash.min.js">',
                        '    <script src="engine.js"></script>\n'
                        '    <script src="replay-data.js"></script>\n'
                        '    <script>const randomState = seedRandom(replayData.seed);</script>\n'
                        '    <script type="text/javascript" src="libs/lodash.min.js">')
    page = page.replace("</head>", '<style>.container > :not(.header,.challenge,.world,.footer), '
                        '.header a { display: none } .innerworld { pointer-events: none }</style></head>')
    page = page.replace("</body>", '<script src="replay-player.js"></script></body>')
    (checkout / "replay.html").write_text(page)
    for name in ("engine.js", "replay-player.js"):
        shutil.copyfile(HERE / name, checkout / name)
    # The browser verifies native counters and outcome. The verifier checks the derived score.
    native_metrics = {key: value for key, value in final["metrics"].items() if key != "dispatch_score"}
    data = {"seed": instance["seed"], "challenge": instance["challenge"],
            "actions": [row["action"] for row in steps], "metrics": native_metrics}
    (checkout / "replay-data.js").write_text("const replayData = " + json.dumps(data) + ";\n")
    return checkout / "replay.html"


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("instance", type=Path)
    parser.add_argument("trace", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--archive", type=Path, help="reuse a local copy of the pinned upstream tarball")
    args = parser.parse_args()
    print(export(args.instance, args.trace, args.output, args.archive))
