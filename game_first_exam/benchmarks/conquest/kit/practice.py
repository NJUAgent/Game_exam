"""Send source text, never paths or command lines, to the practice service."""
import argparse
import json
from pathlib import Path
import urllib.error
import urllib.request

from service_connection import NotReady, service_urls, wait_for_ready


def time_left():
    # Advisory, including setup time. Harbor enforces the actual session deadline.
    return json.loads(Path("/run/rcb-limits/usage.json").read_bytes())["time_left_s"]


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("command", choices=["status", "play", "validate"])
    parser.add_argument("--bot", type=Path, default=Path("/app/output/bot.js"))
    parser.add_argument("--seed", type=int, default=101)
    parser.add_argument("--seat", type=int, default=1, choices=[1, 2])
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--opponent", choices=["builtin", "self"], default="builtin")
    group.add_argument("--opponent-file", type=Path)
    parser.add_argument("--out", type=Path, default=Path("/app/practice.json"))
    args = parser.parse_args()
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))

    def probe(url, remaining):
        try:
            with opener.open(url + "/status", timeout=min(remaining, 3)) as response:
                return json.load(response)
        except OSError as exc:
            raise NotReady(str(exc)) from exc

    url, status = wait_for_ready(service_urls(), probe, timeout=60, interval=.25)
    if args.command == "status":
        print(json.dumps(dict(status, time_left_s=time_left())))
        return
    body = dict(source=args.bot.read_bytes().decode(), seed=args.seed, seat=args.seat, opponent=args.opponent)
    if args.opponent_file:
        body.update(opponent="custom", other=args.opponent_file.read_bytes().decode())
    request = urllib.request.Request(url + "/practice", json.dumps(body).encode(),
                                     {"Content-Type": "application/json"})
    try:
        with opener.open(request, timeout=40) as response:
            result = json.load(response)
    except urllib.error.HTTPError as exc:
        raise SystemExit(exc.read().decode()) from exc
    result["time_left_s"] = time_left()
    args.out.write_text(json.dumps(result, indent=2))
    print(json.dumps({k: v for k, v in result.items() if k != "transcript"}, indent=2))
    if args.command == "validate" and "PLR" + str(args.seat) in result["game"]["faults"]:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
