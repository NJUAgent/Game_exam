"""Bounded line transport for the private practice service."""
import json

PRACTICE_STOP = 1 << 32
PORT = 8765
IO_TIMEOUT = 10
STYLES = ("auto", "open", "brick", "water", "steel")
PLAYER_LIMIT = 8192
REPLAY_LIMIT = 4 << 20


def send(stream, message):
    stream.write(json.dumps(message, ensure_ascii=True, separators=(",", ":")).encode() + b"\n")
    stream.flush()


def read(stream, limit):
    line = stream.readline(limit + 1)
    if not line.endswith(b"\n") or len(line) > limit:
        raise ValueError("invalid message framing")
    result = json.loads(line)
    if not isinstance(result, dict):
        raise ValueError("expected an object")
    return result


def start_fields(message):
    if set(message) != {"seed", "style", "seat"}:
        raise ValueError("expected a seed, style and seat")
    seed, style, seat = (message[k] for k in ("seed", "style", "seat"))
    if (type(seed) is not int or not 0 <= seed < PRACTICE_STOP or style not in STYLES
            or (seat is not None and (type(seat) is not int or seat not in (0, 1)))):
        raise ValueError("invalid practice settings")
    return seed, style, seat
