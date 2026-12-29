"""Check the published development PGNs with python-chess, without a model or engine."""
import hashlib
import json
from pathlib import Path

import chess.pgn


def main():
    folder = Path(__file__).resolve().parent / "examples"
    rows = json.loads((folder / "replay-evidence.json").read_text(encoding="utf-8"))
    for row in rows:
        pgn = folder / row["pgn"]
        if hashlib.sha256(pgn.read_bytes()).hexdigest() != row["pgn_sha256"]:
            raise ValueError(f"{pgn.name}: published bytes differ")
        with pgn.open(encoding="utf-8") as stream:
            game = chess.pgn.read_game(stream)
            if game is None or game.errors or chess.pgn.read_game(stream) is not None:
                raise ValueError(f"{pgn.name}: expected exactly one valid PGN")
        board = game.end().board()
        result = board.result(claim_draw=True)
        if (board.ply(), result, game.headers["Result"]) != (row["legal_plies"], row["board_result"], result):
            raise ValueError(f"{pgn.name}: native trajectory does not match the evidence record")
        print(pgn.name, result, board.ply())


if __name__ == "__main__":
    main()
