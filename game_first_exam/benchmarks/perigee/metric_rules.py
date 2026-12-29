"""Grade the best actual flight and validate its trusted evidence."""
import math

from instance_schema import CHALLENGES, OUTCOMES, PARS, PREVIEWS, SHOTS, TICKS


def flight_score(flight, goal_radius):
    if flight["status"] == "Goal reached":
        return 100
    distance = flight["closest_distance"]
    return max(0, min(99, math.floor(100 * (3 * goal_radius - distance) / (2 * goal_radius))))


def validate_metrics(final, instance):
    metrics = final["metrics"]
    family = instance["family"]
    radius = CHALLENGES[family][2]
    flights = metrics["flights"]
    previews_used = metrics["previews_used"]
    if (not isinstance(flights, list) or len(flights) > SHOTS
            or type(previews_used) is not int or not 0 <= previews_used <= PREVIEWS
            or len(flights) + previews_used > final["steps"]
            or type(metrics["par"]) is not int or metrics["par"] != PARS[family]):
        raise ValueError("invalid Perigee flight accounting")

    for flight in flights:
        status, ticks, distance = (flight[key] for key in ("status", "flight_ticks", "closest_distance"))
        if (status not in OUTCOMES | {"Flight limit"}
                or type(ticks) is not int or not 1 <= ticks <= TICKS
                or (status == "Flight limit" and ticks != TICKS)
                or type(distance) not in (int, float) or not math.isfinite(distance) or distance < 0
                or (distance <= radius) != (status == "Goal reached")):
            raise ValueError("invalid Perigee flight metrics")

    last = flights[-1]["status"] if flights else None
    won = last == "Goal reached"
    if any(f["status"] == "Goal reached" for f in flights[:-1]):
        raise ValueError("flight recorded after a Perigee hit")
    score = max((flight_score(flight, radius) for flight in flights), default=0)
    terminated = won or (len(flights) == SHOTS and last in OUTCOMES)
    truncated = len(flights) == SHOTS and last == "Flight limit"
    if (final["terminated"] != terminated or final["truncated"] != truncated or final["success"] != won
            or type(metrics["proximity_score"]) is not int or metrics["proximity_score"] != score
            or final["return"] != int(won)):
        raise ValueError("inconsistent Perigee score or completion")
