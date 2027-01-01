"""Frozen Solo variants. Imported by the host, simulator and isolated verifier."""
from typing import NamedTuple

BENCHMARK = "fm_bench"
SCHEMA_VERSION = "1.0.0"
SOURCE_COMMIT = "47eb43922af60eebf080336ec60b029164c79e17"
FIELDS = {"source_commit", "years", "club", "opponents", "draft", "sealed_bids", "revival"}
PROFILES = {"solo-tools-v1"}
METRICS = {"s_final"}
REDUCERS = {("family_macro", "1.0.0")}
CAPABILITIES = {"images": False, "action_mode": "text", "timing": "action-stepped", "native_truncation": False}
YEARS = 20
LIMIT = 20_000


class Scenario(NamedTuple):
    seed: int
    opponents: str
    queries: int
    negotiations: int
    survival: bool
    reference: float


# References are the corresponding oracle_v4 scores rounded down to cents.
SCENARIOS = {
    "solo-20y":      Scenario(1,    "555",      30, 10, False, 108.51),
    "elite-league":  Scenario(1024, "all-hard", 30, 10, False, 98.60),
    "limited-intel": Scenario(2026, "555",       8,  4, False, 101.67),
    "survival":      Scenario(7,    "555",      30, 10, True,  105.09),
    "ultimate":      Scenario(42,   "all-hard",  8,  4, True,  104.75),
}


def engine_options(family):
    case = SCENARIOS[family]
    # "555" activates the upstream tier allocator. tier_order determines the actual lineup.
    overrides = {"draft": {"enabled": True}, "market_ai": {"sealed_bids": True},
                 "opponents": {"tier_mix": "555"}, "revival": {"enabled": not case.survival}}
    if case.opponents == "all-hard":
        overrides["opponents"]["tier_order"] = ["hard"] * 15
    if (case.queries, case.negotiations) != (30, 10):
        overrides["stops"] = {"query_budget": case.queries, "offer_budget": case.negotiations}
    if case.survival:
        # Without bailouts the engine normally settles administration probabilistically.
        overrides["economy"] = {"admin_settle_prob": 1.0}
        overrides["board"] = {"target_cushion": 0, "patience_min": 2, "patience_max": 2,
                              "fire_vote_below": 25, "fire_below": 15, "finance_penalty": -5}
    return dict(seed=case.seed, years=YEARS, player_club="mid", param_overrides=overrides)


def validate(value):
    if (value["env_id"] != "FM-Bench-Solo" or value["source_commit"] != SOURCE_COMMIT
            or value["family"] not in SCENARIOS):
        raise ValueError("expected a frozen FM-Bench Solo world")
    case = SCENARIOS[value["family"]]
    revival = not case.survival
    if (type(value["years"]) is not int or value["years"] != YEARS or value["seed"] != case.seed
            or value["max_steps"] != LIMIT or value["club"] != "mid" or value["opponents"] != case.opponents
            or value["revival"] is not revival
            or value["draft"] is not True or value["sealed_bids"] is not True):
        raise ValueError("unexpected Solo configuration")
    if value["capabilities"] != CAPABILITIES or value["metric_spec"]["success_label"] != "completed_horizon":
        raise ValueError("unexpected FM-Bench capabilities or objective")
