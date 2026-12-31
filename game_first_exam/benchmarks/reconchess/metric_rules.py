"""Check native win/draw evidence before assigning a win."""
from config_schema import mapping


def validate_metrics(final, instance):
    metrics = final["metrics"]
    mapping(metrics, {"success", "winner", "win_reason", "native_plies"}, label="ReconChess metrics")
    winner, reason = metrics["winner"], metrics["win_reason"]
    if winner not in (None, "white", "black"):
        raise ValueError("invalid ReconChess winner")
    if type(metrics["native_plies"]) is not int or not 0 <= metrics["native_plies"] <= 240:
        raise ValueError("invalid native ply count")
    if final["terminated"]:
        if reason not in ("KING_CAPTURE", "TURN_LIMIT", "MOVE_LIMIT") or (reason == "KING_CAPTURE") != (winner is not None):
            raise ValueError("inconsistent ReconChess native outcome")
    elif winner is not None or reason is not None:
        raise ValueError("unfinished chess game has a verdict")
    won = winner == instance["color"]
    if final["success"] != won or type(metrics["success"]) is not int or metrics["success"] != int(won) or final["return"] != int(won):
        raise ValueError("ReconChess win and return disagree")
