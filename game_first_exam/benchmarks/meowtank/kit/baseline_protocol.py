"""Bounded HTTP message bodies for the private practice service."""
import json

PRACTICE_STOP = 1 << 32
PORT = 8765
IO_TIMEOUT = 10
STYLES = ("auto", "open", "brick", "water", "steel")
PLAYER_LIMIT = 8192
REPLAY_LIMIT = 4 << 20


def encode(message):
    return json.dumps(message, ensure_ascii=True, separators=(",", ":")).encode()


def read_body(stream, headers, limit):
    lengths = headers.get_all("Content-Length", [])
    if len(lengths) != 1 or "Transfer-Encoding" in headers:
        raise ValueError("expected a single bounded body")
    size = int(lengths[0])
    if not 0 < size <= limit:
        raise ValueError("invalid body size")
    raw = stream.read(size)
    if len(raw) != size:
        raise ValueError("incomplete body")
    result = json.loads(raw)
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
