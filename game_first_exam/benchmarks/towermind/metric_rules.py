"""Validate the simulator's native feedback and the terminal exam result."""
import math
import re

from config_schema import HASH
from instance_schema import ACTION_LENGTH, ACTION_PATTERN, INITIAL_HEALTH, WAIT, exam_points


def finite(x):
    return type(x) in (int, float) and math.isfinite(x)


def check_decisions(m, steps):
    decisions = m["decisions"]
    waves = m["total_waves"]
    if (not isinstance(decisions, list) or len(decisions) != steps or not steps
            or type(waves) is not int or waves != 5
            or not finite(m["game_seconds"]) or m["game_seconds"] <= 0):
        raise ValueError("invalid TowerMind progress")
    health, wave, reward, counted, invalid = INITIAL_HEALTH, 0, 0.0, 0, 0
    active = m["agent_steps"]
    for index, row in enumerate(decisions):
        if not isinstance(row, list) or len(row) != 7:
            raise ValueError("invalid TowerMind decision")
        command, kind, error, hp, current_wave, delta, state = row
        if (not isinstance(command, str) or len(command) > ACTION_LENGTH
                or not re.fullmatch(ACTION_PATTERN, command)
                or type(kind) is not int or kind != int(command.split()[-1])
                or type(error) is not int or not finite(delta)
                or not isinstance(state, str) or not HASH.fullmatch(state)
                or type(hp) is not int or not 0 <= hp <= health or health == 0
                or type(current_wave) is not int or not wave <= current_wave <= waves):
            raise ValueError(f"invalid native evidence at decision {index + 1}")
        if index >= active and command != WAIT:
            raise ValueError("only forced waits permitted after handoff")
        if kind != 6:
            counted += 1
            invalid += int(error > 0)
        reward += delta
        wave, health = current_wave, hp

    before = decisions[active - 1][3] if active else INITIAL_HEALTH
    if (health != m["base_health"] or before != m["health_at_handoff"]
            or type(m["wave_reached"]) is not int or wave != m["wave_reached"]
            or reward != m["native_return"] or counted != m["native_counted_actions"]
            or invalid != m["native_invalid_actions"]):
        raise ValueError("TowerMind decision totals disagree with sealed metrics")


def validate_metrics(final, instance):
    m = final["metrics"]
    steps = final["steps"]
    hp = m["base_health"]
    exam = instance["family"] != "development"
    if type(hp) is not int or not 0 <= hp <= INITIAL_HEALTH:
        raise ValueError("invalid TowerMind base health")
    if type(m["native_decisions"]) is not int or m["native_decisions"] != steps:
        raise ValueError("TowerMind decision count disagrees with the service")
    if not finite(m["native_return"]) or m["native_return"] != final["return"]:
        raise ValueError("TowerMind cumulative return disagrees with the service")

    active = steps
    if exam or "agent_steps" in m:
        active, waits, before = m["agent_steps"], m["settlement_steps"], m["health_at_handoff"]
        triggers = ("time_limit", "agent_finished") if waits else (final["reason"],)
        if (type(active) is not int or type(waits) is not int or min(active, waits) < 0
                or active + waits != steps or type(before) is not int or not hp <= before <= INITIAL_HEALTH
                or (not waits and before != hp) or m["control_end"] not in triggers):
            raise ValueError("invalid TowerMind control and settlement evidence")
    counted, invalid = m["native_counted_actions"], m["native_invalid_actions"]
    if type(counted) is not int or type(invalid) is not int or not 0 <= invalid <= counted <= active:
        raise ValueError("invalid TowerMind action counts")
    terminal = final["reason"] == "native_terminated"
    if final["success"] != (terminal and hp > 0):
        raise ValueError("TowerMind success requires a completed native level with the base alive")
    if exam:
        if (not terminal or not final["terminated"] or final["truncated"]
                or type(m["exam_score"]) is not int or m["exam_score"] != exam_points(hp)):
            raise ValueError("TowerMind exam requires a natural ending and matching health score")
        check_decisions(m, steps)
