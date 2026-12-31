"""Frozen Screeps layouts, command interpreter and objective ratios."""
from config_schema import HASH, validate_engine_versions

BENCHMARK = "screeps"
SCHEMA_VERSION = "1.0.0"
FIELDS = {"source_commit", "engine_versions", "bot_sha256"}
METRICS = {"objective_fraction"}
PROFILES = {"native-orders-v2"}
REDUCERS = {("family_macro", "1.0.0")}
CAPABILITIES = {"images": False, "action_mode": "enum", "timing": "action-stepped", "native_truncation": False}
SOURCE_COMMIT = "703645f408dbe770cbe8cb640c5ed8995f5e1c44"
ENGINE_VERSIONS = {"screeps": "4.3.0", "screeps-engine": "4.3.0", "screeps-server-mockup": "1.5.1"}
TEAM_SHA256 = "474db8c77a00c2cb0dc4a0c712ade81fa6a45c3d1679780f384a2a855ae6849f"


# Each terrain rectangle is inclusive (left, top, right, bottom). Sources are
# A, B, then the optional shared mine strictly between A and B in x.
def room(family, ticks, controller, sources, deliveries=None, upgrades=(50, 50), *,
         walls=(), swamps=(), energy=None, site=None, work=0, checkpoint=None):
    return dict(family=family, ticks=ticks, controller=controller, sources=sources,
                deliveries=deliveries, upgrades=upgrades, walls=walls, swamps=swamps,
                energy=energy or (3000,) * len(sources), site=site, work=work, checkpoint=checkpoint)


CHECK_TICK = 299
ISSUE_TICK = {"S3-1": 110, "D4-1": 180, "D4-2": 180, "D4-3": 180}


def stage(a, b, built, total=0):
    # Every checkpoint also requires both final deliveries.
    return {"upgraded": [a, b], "built": built, "combined": total}


def allocation(ticks, energy, site, work):
    return room("allocate", ticks, (30, 34), ((14, 34), (38, 15), (27, 30)),
                (75, 75), walls=((17, 28, 24, 28), (27, 28, 34, 28), (34, 8, 34, 23)),
                swamps=((30, 21, 32, 24),), energy=energy, site=site, work=work)


ROOMS = {
    "S2-1": room("expand", 315, (27, 32), ((17, 18), (35, 22))),
    "S2-3": room("expand", 300, (24, 16), ((19, 30), (32, 33))),
    "E4": room("expand", 338, (13, 30), ((12, 22), (29, 37))),
    "S3-1": room("coordinate", 378, (20, 34), ((10, 14), (34, 29)),
                 walls=((18, 8, 18, 20), (18, 23, 18, 33)), swamps=((19, 22, 22, 23),)),
    "S3-2": room("coordinate", 367, (21, 14), ((11, 15), (35, 31)), (50, 100), (120, 60),
                 walls=((18, 9, 18, 21), (18, 24, 18, 35)), swamps=((20, 23, 22, 24),)),
    "C4": room("coordinate", 410, (35, 33), ((16, 35), (39, 18)), (50, 125),
               walls=((21, 27, 31, 27), (32, 13, 32, 22)), swamps=((32, 24, 36, 25),)),
    "A4": room("allocate", 407, (15, 19), ((11, 13), (33, 27), (22, 18)),
               (50, 100), (120, 70), walls=((19, 9, 19, 19), (19, 23, 19, 31)),
               energy=(100, 150, 100), site=(24, 20), work=100, checkpoint=stage(70, 20, 100)),
    "B4": room("allocate", 453, (35, 33), ((18, 28), (39, 38), (28, 34)),
               (100, 50), (70, 120), walls=((32, 18, 32, 27), (32, 31, 32, 41)),
               energy=(150, 100, 100), site=(26, 32), work=150, checkpoint=stage(0, 50, 150)),
    "D4-1": allocation(450, (200, 100, 150), (18, 32), 200),
    "D4-2": allocation(420, (100, 200, 150), (35, 19), 200),
    "D4-3": allocation(460, (200, 100, 180), (18, 32), 250),
}

TRANSPORT = (((100, 50), (50, 135)), ((50, 75), (70, 115)), ((50, 100), (95, 95)))
ALLOCATION = ((110, 80), (95, 95), (80, 110))
STAGES = {
    "D4-1": (stage(30, 0, 150), stage(0, 0, 200, 40), stage(0, 40, 200)),
    "D4-2": (stage(40, 0, 200), stage(0, 0, 200, 40), stage(0, 30, 200)),
    "D4-3": (stage(40, 0, 250), stage(0, 0, 250, 40), stage(0, 40, 250)),
}


def targets(room_id, number):
    layout = ROOMS[room_id]
    if type(number) is not int or number not in ((1, 2, 3) if room_id in ISSUE_TICK else (0,)):
        raise ValueError("unexpected assignment")
    if room_id == "S3-1":
        deliveries, upgrades = TRANSPORT[number - 1]
        checkpoint = None
    elif room_id in STAGES:
        deliveries, upgrades = layout["deliveries"], ALLOCATION[number - 1]
        checkpoint = STAGES[room_id][number - 1]
    else:
        deliveries, upgrades, checkpoint = layout["deliveries"], layout["upgrades"], layout["checkpoint"]
    return {"id": number, "issued_at": ISSUE_TICK.get(room_id, 0),
            "deliveries": list(deliveries) if deliveries else None, "upgrades": list(upgrades),
            "checkpoint": checkpoint}


def assignment(room_id, ticket, practice=0):
    """Parse the single sim's host ticket. Unscheduled practice has no plan digest."""
    if ticket:
        digest, round_id, room, number = ticket.split(":")
        if (not HASH.fullmatch(digest) or room != room_id or round_id not in ("1", "2", "3")
                or number not in ("0", "1", "2", "3")):
            raise ValueError("invalid Screeps session")
        return digest, int(round_id), targets(room_id, int(number))
    return None, None, targets(room_id, practice)


def checkpoint_met(goal, counters):
    need = goal["checkpoint"]
    if not need:
        return True
    return bool(counters and counters["ticks"] == CHECK_TICK
                and counters["built"] >= need["built"] and sum(counters["upgraded"]) >= need["combined"]
                and all(x >= y for x, y in zip(counters["delivered"], goal["deliveries"]))
                and all(x >= y for x, y in zip(counters["upgraded"], need["upgraded"])))


def objective(room_id, level, progress, delivered, upgraded, built=0, *, number=0, checkpoint=None):
    goal = targets(room_id, number)
    work = ROOMS[room_id]["work"]
    u = 1 if level >= 2 else progress / 200
    goals = goal["deliveries"]
    d = (min(x / y for x, y in zip(delivered, goals)) if goals
         else sum(delivered) / 100)
    contribution = min(x / y for x, y in zip(upgraded, goal["upgrades"]))
    road = built / work if work else 1
    bottleneck = min(u, d, contribution, road)
    full = level >= 2 and bottleneck == 1 and checkpoint_met(goal, checkpoint)
    return .75 * (.25 * u + .75 * bottleneck) + .25 * int(full)


def validate(value):
    if value["seed"] != 0:
        raise ValueError("unexpected room seed")
    layout = ROOMS.get(value["env_id"])
    if (not layout or value["family"] != layout["family"] or value["max_steps"] != layout["ticks"]
            or value["bot_sha256"] != TEAM_SHA256 or value["observation_profile"] != "native-orders-v2"):
        raise ValueError("inconsistent room, budget or order interpreter")
    expected = ("objective_fraction", "all_objectives_completed")
    metric = value["metric_spec"]
    if value["capabilities"] != CAPABILITIES or (metric["primary"], metric["success_label"]) != expected:
        raise ValueError("unsupported Screeps profile")
    if value["source_commit"] != SOURCE_COMMIT:
        raise ValueError("unexpected Screeps source revision")
    validate_engine_versions(value["engine_versions"], ENGINE_VERSIONS)
