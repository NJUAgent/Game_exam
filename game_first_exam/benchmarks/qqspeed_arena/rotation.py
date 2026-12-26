"""Bind four independent starts to one set of Harbor receipts without re-training."""

from arena_core import config, digest
from match import load_roster, read, save

FORMAT = "qqspeed-series/1.0"
ROUNDS = 4


def schedule(roster):
    base, programs = load_roster(roster)
    entries = base["entries"]
    names = [e["label"] for e in entries]
    if len(set(names)) != ROUNDS:
        raise ValueError("duplicate participant")
    return {
        "protocol": FORMAT,
        "roster": digest(base),
        "engine": base["engine"],
        "family": base["family"],
        "mode": base["mode"],
        "ranking": "finish_count_then_sum_of_race_scores",
        "participants": [
            dict(
                name=e["label"],
                receipt=e["sha256"],
                version=e["version"],
                policy=digest(program) if program is not None else None,
            )
            for e, program in zip(entries, programs, strict=True)
        ],
        "grids": [names[n:] + names[:n] for n in range(ROUNDS)],
    }


def heat(roster, n):
    """Only the trusted per-seat wrapper changes. The original receipt never changes."""
    if type(n) is not int or not 0 <= n < ROUNDS:
        raise ValueError("round index")
    base, programs = load_roster(roster)
    rows, envelopes = [], []
    for slot in range(ROUNDS):
        i = (slot + n) % ROUNDS
        entry, program = base["entries"][i], programs[i]
        profile = config(base["family"], base["mode"], slot)
        raw = None
        if program is not None:
            raw = dict(task=digest(profile), bundle=program, version=entry["version"])
        rows.append(dict(entry, profile=profile, sha256=digest(raw) if raw else None))
        envelopes.append(raw)
    return dict(base, entries=rows), envelopes


def prepare_rounds(roster, rounds):
    manifest = schedule(roster)
    rounds.mkdir(parents=True, exist_ok=False, mode=0o700)
    save(rounds / "schedule.json", manifest)
    for n in range(ROUNDS):
        dest = rounds / str(n + 1) / "roster"
        dest.mkdir(parents=True)
        entry, envelopes = heat(roster, n)
        save(dest / "roster.json", entry)
        for i, raw in enumerate(envelopes):
            if raw is not None:
                save(dest / f"{i}.json", raw)
    check_rounds(roster, rounds)


def check_rounds(roster, rounds):
    manifest = schedule(roster)
    if read(rounds / "schedule.json") != manifest:
        raise ValueError("changed schedule or original submissions")
    for n in range(ROUNDS):
        expected, sealed = heat(roster, n)
        folder = rounds / str(n + 1) / "roster"
        actual, programs = load_roster(folder)
        if expected != actual:
            raise ValueError("unexpected start list")
        for i, raw in enumerate(sealed):
            path = folder / f"{i}.json"
            if (
                path.exists() != (raw is not None)
                or raw is not None
                and (read(path) != raw or programs[i] != raw["bundle"])
            ):
                raise ValueError("changed frozen policy")
    return manifest


def rank_series(manifest, finals):
    """Only verified heats qualify. Sum exact fractions to keep ties order-independent."""
    from fractions import Fraction
    import math

    people = manifest["participants"]
    names = [x["name"] for x in people]
    grids = [names[i:] + names[:i] for i in range(ROUNDS)]
    if (
        len(finals) != ROUNDS
        or len(set(names)) != ROUNDS
        or len(names) != ROUNDS
        or manifest["grids"] != grids
        or manifest["protocol"] != FORMAT
    ):
        raise ValueError("one result per rotated start required")
    rows = {
        p["name"]: dict(
            name=p["name"], policy=p["policy"], finishes=0, races=[], points=Fraction(), finish_ticks=0
        )
        for p in people
    }
    for n, (grid, final) in enumerate(zip(grids, finals, strict=True), 1):
        if [r["name"] for r in final["results"]] != grid:
            raise ValueError("wrong round or grid")
        for slot, result in enumerate(final["results"]):
            row = rows[result["name"]]
            if result["slot"] != slot or result["place"] not in range(1, 5):
                raise ValueError("wrong scoring identity")
            if result["finished"]:
                ticks = result["finish_tick"]
                value = 10 * (11 - result["place"]) - Fraction(ticks, 1800)
                row["finish_ticks"] += ticks
                row["finishes"] += 1
            elif result["end_reason"] in ("timeout", "grace_expired"):
                value = 40 * Fraction(str(result["progress"]))
            elif result["end_reason"] in ("no_submission", "driver_error", "wall_timeout"):
                value = Fraction()
            else:
                raise ValueError("invalid result")
            if not math.isclose(float(value), result["score"], rel_tol=0, abs_tol=1e-10):
                raise ValueError("inconsistent race score")
            row["points"] += value
            row["races"].append(dict(result, round=n))

    def key(r):
        return r["finishes"], r["points"]

    ordered = sorted(rows.values(), key=key, reverse=True)
    for r in ordered:
        r["rank"] = 1 + sum(key(o) > key(r) for o in ordered)
    for r in ordered:
        r["points_exact"] = str(r["points"])
        r["points"] = float(r["points"])
        r["mean_finish_s"] = r["finish_ticks"] / (60 * r["finishes"]) if r["finishes"] else None
    return ordered


def verify_series(roster, rounds, *, native=True):
    from match import verify

    manifest = check_rounds(roster, rounds)
    finals = []
    for n in range(1, ROUNDS + 1):
        folder = rounds / str(n)
        if not (folder / "roster/official-started").is_dir() or not (folder / "match/started").is_file():
            raise ValueError("missing start authorization")
        finals.append(verify(folder / "match", folder / "roster", native=native))
    if len({f["renderer"] for f in finals}) != 1:
        raise ValueError("renderer changed between rounds")
    return dict(
        **manifest,
        standings=rank_series(manifest, finals),
        records=[
            dict(round=n, final=digest(f), trace=f["trace"], grid_digest=f["roster"])
            for n, f in enumerate(finals, 1)
        ],
    )
