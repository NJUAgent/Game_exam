"""Check the native binary completion result from the isolated simulator."""

from config_schema import instance_schema, mapping


def _completed(entry, quantity):
    # All five frozen evaluators emit integers. Some report an event flag,
    # others an absolute total (crafting, friendship) or a cumulative change.
    if type(quantity) is not int:
        raise ValueError("invalid native task quantity")
    evaluator = entry["evaluator"]
    if evaluator in {"location", "sleep"}:
        # Exploration sets current_quantity to 1 when the event occurs.
        if quantity not in (0, 1):
            raise ValueError("invalid native event flag")
        return quantity == 1

    # Cancelling a quest measures the net reduction in active quests. Taking
    # another quest can make this counter negative in a legitimate loss.
    if quantity < 0 and evaluator != "quit":
        raise ValueError("negative native task quantity")
    # A batch, a stack sale or a backpack upgrade can overshoot the target.
    return quantity >= entry["quantity"]


def validate_metrics(final, instance):
    metrics = final["metrics"]
    mapping(metrics, {"success", "native_quantity", "native_steps"}, label="StarDojo metrics")
    if type(metrics["native_steps"]) is not int or metrics["native_steps"] != final["steps"]:
        raise ValueError("invalid native step count")

    entry = instance_schema("stardojo").CATALOG[instance["env_id"]]
    quantity = metrics["native_quantity"]
    completed = _completed(entry, quantity)
    if final["steps"] == 0 and quantity != 0:
        raise ValueError("native progress without an action")
    if (type(metrics["success"]) is not int or metrics["success"] != int(completed)
            or final["success"] is not completed):
        raise ValueError("native task progress disagrees with completion")
    if (final["terminated"] is not completed or final["truncated"] is not False
            or (final["reason"] == "native_terminated") != completed or final["return"] != int(completed)):
        raise ValueError("inconsistent StarDojo terminal reward")
