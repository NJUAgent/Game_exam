"""Private paired Tank schedule. Practice and official seeds cannot overlap."""
from collections import Counter
import hashlib
import json
from pathlib import Path
import secrets

PRACTICE_STOP = 1 << 32
OFFICIAL_START = 1 << 62
OFFICIAL_STOP = 1 << 63
STYLES = ("open", "brick", "water", "steel")
COUNTS = (4, 4, 4, 3)


def validate(schedule):
    if set(schedule) != {"version", "salt", "maps"} or schedule["version"] != 1:
        raise ValueError("unknown schedule format")
    salt = schedule["salt"]
    if not isinstance(salt, str) or len(bytes.fromhex(salt)) != 32:
        raise ValueError("expected a 32-byte schedule salt")
    maps = schedule["maps"]
    if not isinstance(maps, list) or len(maps) != 15:
        raise ValueError("expected 15 maps and two seats per map")
    seeds, counts = set(), Counter()
    for row in maps:
        if set(row) != {"seed", "style", "first_a_seat"}:
            raise ValueError("invalid map fields")
        seed = row["seed"]
        if type(seed) is not int or not OFFICIAL_START <= seed < OFFICIAL_STOP or seed in seeds:
            raise ValueError("official seeds must be distinct and in the reserved namespace")
        if row["style"] not in STYLES or type(row["first_a_seat"]) is not int or row["first_a_seat"] not in (0, 1):
            raise ValueError("invalid map style or seat")
        seeds.add(seed)
        counts[row["style"]] += 1
    if counts != dict(zip(STYLES, COUNTS)):
        raise ValueError("incorrect official style distribution")
    return schedule


def encoded(schedule):
    return json.dumps(validate(schedule), sort_keys=True, separators=(",", ":")).encode()


def commitment(schedule):
    return hashlib.sha256(encoded(schedule)).hexdigest()


def prepare(run):
    run = Path(run)
    run.mkdir(mode=0o700)
    maps = []
    seeds = set()
    for style, count in zip(STYLES, COUNTS):
        for _ in range(count):
            seed = OFFICIAL_START + secrets.randbelow(OFFICIAL_STOP - OFFICIAL_START)
            while seed in seeds:
                seed = OFFICIAL_START + secrets.randbelow(OFFICIAL_STOP - OFFICIAL_START)
            seeds.add(seed)
            maps.append({"seed": seed, "style": style})
    random = secrets.SystemRandom()
    random.shuffle(maps)
    first_seats = [0] * 8 + [1] * 7
    random.shuffle(first_seats)
    for row, seat in zip(maps, first_seats):
        row["first_a_seat"] = seat
    schedule = {"version": 1, "salt": secrets.token_hex(32), "maps": maps}
    (run / "private-schedule.json").write_bytes(encoded(schedule))
    proof = commitment(schedule)
    (run / "schedule.sha256").write_text(proof + "\n")
    return proof


def load(run):
    run = Path(run)
    schedule = json.loads((run / "private-schedule.json").read_bytes())
    proof = (run / "schedule.sha256").read_text().strip()
    if commitment(schedule) != proof:
        raise ValueError("schedule does not match the pre-development commitment")
    return schedule


def games(schedule):
    for number, row in enumerate(validate(schedule)["maps"], 1):
        for index in (0, 1):
            yield {
                "id": f"map{number:02d}-{index + 1}",
                "map": number,
                "seed": row["seed"],
                "style": row["style"],
                "a_seat": row["first_a_seat"] ^ index,
            }
