"""Run each practice match against the sealed opponent; accept only player orders."""
from http.server import BaseHTTPRequestHandler
from pathlib import Path
import socketserver
import sys
import threading

from baseline_protocol import IO_TIMEOUT, PLAYER_LIMIT, PORT, encode, read_body, start_fields

KIT = Path("/srv/kit")
sys.path.insert(0, str(KIT))
import core
import engine

LOCAL_BOT = core.Bot
BASELINE = ["/srv/baseline"]


class ClientSeat(LOCAL_BOT):
    def __init__(self, stream):
        self.stream = stream
        self.dead = None
        self.strikes = self.stderr_dropped = 0
        self.faults, self.used, self.stderr = [], [], []

    def send(self, text, turn):
        self.stream.respond({"turn": turn, "state": text})
        return True

    def receive(self, started, turn):
        reply = self.stream.receive("/orders")
        self.used.append(None)
        if set(reply) == {"orders"} and isinstance(reply["orders"], str):
            if len(reply["orders"]) <= core.MAX_LINE and "\n" not in reply["orders"]:
                return reply["orders"]
        elif set(reply) == {"fault"}:
            kind = reply["fault"]
            if kind == "exit":
                return self.kill(turn, "exit", "candidate exited")
            if kind in ("timeout", "illegal"):
                return self.strike(turn, kind, "candidate reported a fault")
        raise ValueError("invalid reply")

    def close(self):
        pass  # The connection belongs to the handler.


def select_bot(command, limits, caps, affinity):
    if isinstance(command, ClientSeat):
        return command
    return LOCAL_BOT(command, limits, caps, affinity)


def strip_private_fields(replay, seat):
    for i in (0, 1):
        if i == seat:
            continue
        replay["stderr"][i] = []
        replay["stderr_dropped"][i] = 0
        for usage in replay["used_ms"]:
            usage[i] = None
        bot = replay["result"]["bots"][i]
        bot.update(first_ms=0.0, avg_ms=0.0, max_ms=0.0, stderr_tail=[])
        if bot["dead"]:
            bot["dead"] = "practice opponent forfeited"
        for fault in replay["faults"]:
            if fault["seat"] == i:
                fault["detail"] = "practice opponent fault"


class PracticeHandler(BaseHTTPRequestHandler):
    """One match per HTTP/1.1 connection. Each POST advances only its own match."""

    protocol_version = "HTTP/1.1"
    timeout = IO_TIMEOUT
    disable_nagle_algorithm = True

    def log_message(self, *args):
        pass

    def receive(self, path):
        self.raw_requestline = self.rfile.readline(256)
        if not self.raw_requestline.endswith(b"\r\n") or not self.parse_request():
            raise ValueError("malformed practice request")
        if self.command != "POST" or self.path != path or Path("/tmp/practice-closed").exists():
            raise ValueError("unexpected practice request")
        return read_body(self.rfile, self.headers, PLAYER_LIMIT)

    def respond(self, message, *, final=False):
        data = encode(message)
        self.send_response_only(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(data)))
        if final:
            self.send_header("Connection", "close")
        self.end_headers()
        self.wfile.write(data)

    def handle(self):
        try:
            seed, style, seat = start_fields(self.receive("/practice"))
            commands = [BASELINE, BASELINE]
            names = ["baseline", "baseline"]
            if seat is not None:
                commands[seat] = ClientSeat(self)
                names[seat] = "candidate"
            _, replay = core.run_match(
                engine.Game, commands, names, seed, style=engine.style_number(style),
            )
            strip_private_fields(replay, seat)
            self.respond({"replay": replay}, final=True)
        except (OSError, ValueError, core.MatchError):
            # Never expose process errors, baseline output or tracebacks over the wire.
            return


class PracticeServer(socketserver.ThreadingTCPServer):
    daemon_threads = True
    allow_reuse_address = True
    request_queue_size = 16
    slots = threading.BoundedSemaphore(4)

    def process_request(self, request, address):
        if Path("/tmp/practice-closed").exists():
            self.shutdown_request(request)
            return
        if not self.slots.acquire(blocking=False):
            self.shutdown_request(request)
            return
        try:
            super().process_request(request, address)
        except BaseException:
            self.slots.release()
            raise

    def process_request_thread(self, request, address):
        try:
            super().process_request_thread(request, address)
        finally:
            self.slots.release()


def referee_tool(name):
    if name != "referee":
        raise RuntimeError("practice service ships only the native referee")
    return Path("/srv/referee")


if __name__ == "__main__":
    core.build_tool = referee_tool
    core.Bot = select_bot
    engine.info()
    with PracticeServer(("0.0.0.0", PORT), PracticeHandler) as server:
        server.serve_forever()
