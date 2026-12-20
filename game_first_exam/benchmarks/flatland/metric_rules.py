"""Check train arrivals and any additional service requirements for this route."""

from service_rules import CONTRACTS, efficiency, met


def validate_metrics(final, instance):
    metrics = final["metrics"]
    contract = CONTRACTS.get(instance["family"])
    count = (
        contract["train_count"]
        if contract
        else {"commuter": 3, "express": 8, "junction": 14, "rushhour": 22, "terminal": 32}[
            instance["family"]
        ]
    )
    if (
        len(metrics["arrivals"]) != count
        or metrics["tick"] != final["steps"]
        or metrics["deadline"] != instance["max_steps"]
    ):
        raise ValueError("Unexpected train count or schedule")
    arrived = all(metrics["arrivals"])
    if contract:
        if [t is not None for t in metrics["arrival_ticks"]] != metrics["arrivals"]:
            raise ValueError("Arrival times disagree with train states")
        if any(t is not None and not 1 <= t <= metrics["tick"] for t in metrics["arrival_ticks"]):
            raise ValueError("Invalid arrival time")
        if "due_ticks" in contract:
            for key, value in efficiency(contract, metrics).items():
                if metrics[key] != value:
                    raise ValueError("Inconsistent dispatch statistics")
    win = arrived and (contract is None or met(contract, metrics))
    if (
        final["terminated"] != (arrived or metrics["tick"] == metrics["deadline"])
        or final["truncated"]
    ):
        raise ValueError("Unexpected train termination")
    if final["success"] != win or metrics["win"] != int(win):
        raise ValueError("Arrival count disagrees with result")
