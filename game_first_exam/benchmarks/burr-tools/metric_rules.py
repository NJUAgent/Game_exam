"""Score the number of distinct, actually separated groups, not exploratory slides."""


def separation_score(groups, pieces):
    return round(100 * (len(groups) - 1) / (pieces - 1), 6)


def validate_metrics(final, instance):
    metrics = final["metrics"]
    count = instance["piece_count"]
    groups = metrics["groups"]
    if (not isinstance(groups, list) or not groups or
            any(not isinstance(group, list) or not group or any(type(i) is not int for i in group)
                for group in groups) or sorted(i for group in groups for i in group) != list(range(count))):
        raise ValueError("invalid BurrTools partition")
    moves = metrics["moves"]
    solved = len(groups) == count
    if (type(moves) is not int or not len(groups) - 1 <= moves <= final["steps"] or
            metrics["fully_separated"] is not solved or final["success"] is not solved or
            final["terminated"] is not solved or final["truncated"] or final["return"] != len(groups) - 1):
        raise ValueError("inconsistent BurrTools completion")
    if metrics["separation_score"] != separation_score(groups, count):
        raise ValueError("inconsistent BurrTools score")
