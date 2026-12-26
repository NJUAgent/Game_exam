"""Practice commands for the single-file driver."""
import argparse
import json
import urllib.error
import urllib.request
import uuid
from pathlib import Path

from service_connection import NotReady, service_urls, wait_for_ready


def main():
    p = argparse.ArgumentParser()
    p.add_argument("command", choices=["status", "validate", "practice"])
    p.add_argument("track", nargs="?")
    p.add_argument("--driver", type=Path, default=Path("/app/output/driver.js"))
    p.add_argument("--out", type=Path, default=Path("/app/practice"))
    p.add_argument("--request-id", default=uuid.uuid4().hex)
    args = p.parse_args()
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
    def probe(url, remaining):
        try:
            with opener.open(url + "/status", timeout=min(remaining, 3)) as response:
                return json.load(response)
        except OSError as exc:
            raise NotReady(str(exc)) from exc
    url, status = wait_for_ready(service_urls(), probe, timeout=60, interval=.25)
    if args.command == "status":
        print(json.dumps(status))
        return
    body = {"source": args.driver.read_text(), "track": args.track, "request_id": args.request_id}
    print("request_id =", args.request_id, flush=True)
    req = urllib.request.Request(url + "/" + args.command, data=json.dumps(body).encode(),
                                 headers={"Content-Type": "application/json"})
    try:
        with opener.open(req, timeout=1820) as response:
            result = json.load(response)
    except urllib.error.HTTPError as exc:
        raise SystemExit(exc.read().decode()) from exc
    args.out.mkdir(exist_ok=True, parents=True)
    if "telemetry" in result:
        (args.out / "telemetry.csv").write_text(result.pop("telemetry"))
    (args.out / "summary.json").write_text(json.dumps(result, indent=2))
    (args.out / "log.txt").write_text("\n".join(result["logs"]))
    print(result["summary"])
    print("practice_used =", result["practice_used"])


if __name__ == "__main__":
    main()
