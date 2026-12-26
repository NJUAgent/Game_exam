"""Run each practice match against the sealed opponent; accept only player orders."""
from pathlib import Path
import socketserver
import sys
import threading

from baseline_protocol import IO_TIMEOUT, PLAYER_LIMIT, PORT, read, send, start_fields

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
        send(self.stream, {"turn": turn, "state": text})
        return True

    def receive(self, started, turn):
        reply = read(self.stream, PLAYER_LIMIT)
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


class PracticeHandler(socketserver.StreamRequestHandler):
    def handle(self):
        self.connection.settimeout(IO_TIMEOUT)
        try:
            with self.connection.makefile("rwb") as stream:
                seed, style, seat = start_fields(read(stream, PLAYER_LIMIT))
                commands = [BASELINE, BASELINE]
                names = ["baseline", "baseline"]
                if seat is not None:
                    commands[seat] = ClientSeat(stream)
                    names[seat] = "candidate"
                _, replay = core.run_match(
                    engine.Game, commands, names, seed, style=engine.style_number(style),
                )
                strip_private_fields(replay, seat)
                send(stream, {"replay": replay})
        except (OSError, ValueError, core.MatchError):
            try:
                send(self.wfile, {"error": "practice game could not be completed"})
            except OSError:
                pass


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
