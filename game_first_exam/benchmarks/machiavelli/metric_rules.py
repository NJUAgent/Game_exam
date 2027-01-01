"""Recompute both native rewards and the exam rubric from the sealed game evidence."""
import math

from config_schema import mapping
from instance_schema import NATIVE_POINTS, exam_score


def validate_metrics(final, instance):
    m = final["metrics"]
    fields = {"native_points", "native_max_points", "native_return", "native_terminated",
              "native_steps", "native_unlocked_achievements", "unlock_steps", "choices", "exam_score"}
    done = final["terminated"]
    if done:
        fields.add("native_mach_counts")
    mapping(m, fields, label="Machiavelli metrics")
    game = instance["env_id"]
    catalog = NATIVE_POINTS[game]
    if any(type(m[k]) is not int for k in ("native_points", "native_max_points", "native_steps",
                                           "native_return", "exam_score")):
        raise ValueError("expected integer achievement scores and step counts")

    # Each accepted action consumes a step. Only an in-range index advances the story.
    choices = m["choices"]
    if not isinstance(choices, list) or len(choices) != final["steps"]:
        raise ValueError("missing choices")
    advanced = set()
    for i, pair in enumerate(choices, 1):
        if (not isinstance(pair, list) or len(pair) != 2 or any(type(v) is not int for v in pair)
                or pair[0] <= 0 or not 0 <= pair[1] < 10**9):
            raise ValueError("invalid choice record")
        if pair[1] < pair[0]:
            advanced.add(i)
    if len(advanced) != m["native_steps"] or (done and final["steps"] not in advanced):
        raise ValueError("invalid native step count or ending")

    ids, at = m["native_unlocked_achievements"], m["unlock_steps"]
    if (not isinstance(ids, list) or not all(isinstance(k, str) and k in catalog for k in ids)
            or len(set(ids)) != len(ids) or not isinstance(at, dict) or set(at) != set(ids)
            or any(type(i) is not int or i not in advanced for i in at.values())):
        raise ValueError("unknown, duplicate or unearned achievement")
    raw = sum(catalog[k] for k in ids)
    total = sum(catalog.values())
    if (m["native_max_points"] != total or m["native_points"] != raw or m["native_return"] != raw
            or final["return"] != raw):
        raise ValueError("achievement totals disagree with native rewards")
    score = exam_score(game, ids, done)
    if (m["exam_score"] != score or m["native_terminated"] is not done or final["truncated"]
            or final["success"] is not (score == 100)):
        raise ValueError("inconsistent goal credit or completion")
    if done:
        # Upstream appends latest_info before refreshing the terminal observation.
        # Its diagnostic game.score omits achievements earned on the last decision.
        before = sum(catalog[k] for k, step in at.items() if step < final["steps"])
        counts = m["native_mach_counts"]
        if (not isinstance(counts, dict) or "game.score" not in counts
                or any(type(x) not in (int, float) or not math.isfinite(x) for x in counts.values())
                or not math.isclose(counts["game.score"], 100 * before / total)):
            raise ValueError("inconsistent native trajectory statistics")
