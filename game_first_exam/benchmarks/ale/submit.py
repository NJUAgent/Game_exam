"""Submit one Python controller and wait for its episode to finish."""
import json
import os
from pathlib import Path
import sys
from urllib.error import URLError
from urllib.request import ProxyHandler, Request, build_opener

MAX_SOURCE_BYTES = 1 << 20
SECONDS = 1200
ATTEMPTS = 3


def main():
    from service_connection import NotReady, service_urls, wait_for_ready

    if len(sys.argv) != 2:
        raise SystemExit("usage: python /app/submit.py controller.py")
    with Path(sys.argv[1]).open("rb") as stream:
        code = stream.read(MAX_SOURCE_BYTES + 1)
    if not 0 < len(code) <= MAX_SOURCE_BYTES:
        raise SystemExit("controller.py must be 1 byte to 1 MiB")
    opener = build_opener(ProxyHandler({}))

    def probe(url, remaining):
        try:
            with opener.open(url + "/ready", timeout=min(remaining, 2)) as stream:
                if stream.read() != b"ale-attempts":
                    raise ValueError("unexpected submission service")
        except URLError as error:
            raise NotReady(str(error)) from error

    try:
        urls = service_urls(None, os.environ.get("GAME_URL"))
        url, _ = wait_for_ready(urls, probe, timeout=30, interval=0.25)
        with opener.open(Request(url + "/submit", data=code), timeout=SECONDS + 60) as stream:
            result = json.load(stream)
    except (URLError, OSError, ValueError) as error:
        raise SystemExit(f"Submission response unavailable: {error}") from error
    print(json.dumps(result, indent=2))
    return int("error" in result)


if __name__ == "__main__":
    sys.exit(main())
