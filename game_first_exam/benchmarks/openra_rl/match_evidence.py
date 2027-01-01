"""Check OpenRA's native replay lobby before play and the closed recording after it."""
import hashlib
from pathlib import Path
import re

from instance_schema import MAP_UID


def replay_path(directory, group, seed):
    return Path(directory) / f"{group}-{seed}.orarep"


def _field(block, key):
    values = re.findall(rb"^\t" + key + rb": *([^\r\n]*)", block, flags=re.MULTILINE)
    if len(values) != 1:
        raise ValueError(f"Expected a single replay field {key!r}")
    return values[0].decode("ascii")


def check_lobby(header, group, seed):
    # SyncInfo snapshots before StartGame also include intermediate, unfilled lobbies.
    pregame = header.split(b"\tStartGame", 1)[0]
    _, marker, lobby = pregame.rpartition(b"\x08SyncInfo")
    if not marker or b"\nGlobalSettings:\n" not in lobby:
        raise ValueError("No final OpenRA lobby")
    clients, settings = lobby.split(b"\nGlobalSettings:\n", 1)
    seats = []
    for client in re.findall(rb"^Client@\d+:\n((?:\t[^\n]*\n)+)", clients, re.MULTILINE):
        slot, bot = _field(client, b"Slot"), _field(client, b"Bot")
        if slot or bot:
            seats.append((slot, bot))
    if (sorted(seats) != [("Multi0", group), ("Multi1", "rl-agent")]
            or _field(settings, b"RandomSeed") != str(seed) or _field(settings, b"Map") != MAP_UID):
        raise ValueError(f"Native lobby differs from scheduled {group}/{seed}")


def check_replay(path, group, seed, result=None):
    with path.open("rb") as stream:
        header = stream.read(65536)
        if b"\tStartGame" not in header:
            raise ValueError("Missing game start")
        check_lobby(header, group, seed)
        stream.seek(max(0, path.stat().st_size - 16384))
        _, root, footer = stream.read().rpartition(b"Root:\n")
        players = re.split(rb"\nPlayer@\d+:\n", footer)
        if (not root or len(players) != 3 or _field(players[0], b"MapUid") != MAP_UID
                or _field(players[0], b"MapTitle") != "Singles"
                or any(_field(p, b"IsBot") != "True" for p in players[1:])
                or sorted(_field(p, b"BotType") for p in players[1:]) != sorted([group, "rl-agent"])):
            raise ValueError("Missing or inconsistent OpenRA replay players or map")
        # A game can continue past the last eligible observation at a cutoff.
        # Only natural win/loss results must match the recording's final outcome.
        if result in ("win", "lose"):
            player = next(p for p in players[1:] if _field(p, b"BotType") == "rl-agent")
            if _field(player, b"Outcome") != {"win": "Won", "lose": "Lost"}[result]:
                raise ValueError("Recorded winner differs from the native result")
        stream.seek(0)
        return hashlib.file_digest(stream, "sha256").hexdigest()
