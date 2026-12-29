"""Bind first clears to the fixed original boards, independent of visit order."""
from assembly_rules import assembly
from instance_schema import COUNT, digest


def score(count):
    return round(100 * count / COUNT, 6)


def validate_metrics(final, instance):
    metrics = final["metrics"]
    clears = metrics["first_clears"]
    rows = metrics["levels"]
    if not isinstance(clears, list) or not isinstance(rows, list) or not 1 <= len(rows) <= COUNT:
        raise ValueError("invalid KAtomic campaign evidence")
    seen, won = set(), set()
    moves = 0
    for row in rows:
        n, opening, state = row["level"], row["opening"], row["state"]
        if type(n) is not int or not 1 <= n <= COUNT or n in seen:
            raise ValueError("invalid or duplicate campaign level")
        seen.add(n)
        if (digest(opening) != instance["opening_hashes"][n - 1] or state["target"] != opening["target"]
                or type(state["solved"]) is not bool or type(state["moves"]) is not int or state["moves"] < 0
                or (not state["moves"] and state != opening)):
            raise ValueError("invalid campaign level state")
        moves += state["moves"]
        if state["solved"]:
            won.add(n)
        if row["assembly_score"] != assembly(opening, state["board"], state["solved"])["assembly_score"]:
            raise ValueError("invalid auxiliary score")

    times = metrics["command_times_ns"]
    if (not isinstance(times, list) or len(times) != final["steps"]
            or any(type(t) is not int or t <= 0 for t in times)
            or any(a >= b for a, b in zip(times, times[1:]))):
        raise ValueError("invalid command clock")
    step = timestamp = 0
    for clear in clears:
        if (type(clear["level"]) is not int or clear["level"] not in won
                or type(clear["step"]) is not int or not step < clear["step"] <= final["steps"]
                or type(clear["unix_ns"]) is not int or clear["unix_ns"] <= timestamp
                or times[clear["step"] - 1] != clear["unix_ns"]):
            raise ValueError("inconsistent first clear")
        won.remove(clear["level"])
        step, timestamp = clear["step"], clear["unix_ns"]
    count = len(clears)
    complete = count == COUNT
    if (won or rows[0]["level"] != 1 or type(metrics["native_moves"]) is not int
            or not moves <= metrics["native_moves"] <= final["steps"]
            or type(metrics["completed_count"]) is not int or metrics["completed_count"] != count
            or final["return"] != count or final["success"] != complete or final["terminated"] != complete
            or final["truncated"] or (complete and step != final["steps"])
            or type(metrics["campaign_score"]) is not float or metrics["campaign_score"] != score(count)):
        raise ValueError("inconsistent KAtomic campaign score or ending")
