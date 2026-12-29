"""Trusted Stockfish UCI only. Record bounded node requests separately from observed work."""
from atexit import register
import os
from pathlib import Path
from time import monotonic

import chess.engine


ENGINE = "/engine/stockfish"
POLICY_PREFIX = "stockfish-17.1-avx2-n"
SUPPORTED_NODES = frozenset((512, 2048, 8192, 32768))


class Stockfish:
    def __init__(self, binary=ENGINE):
        self.engine = chess.engine.SimpleEngine.popen_uci(binary, timeout=1.8)
        if "17.1" not in self.engine.id.get("name", ""):
            self.close()
            raise ValueError("Unexpected trusted Stockfish release")
        self.engine.configure({"Threads": 1, "Hash": 16, "SyzygyPath": "<empty>",
                               "Skill Level": 20, "UCI_LimitStrength": False})
        self.engine.ping()

    def close(self):
        self.engine.quit()

    def cpu_ns(self):
        pid = self.engine.transport.get_pid()
        tasks = Path("/proc") / str(pid) / "task"
        return sum(int((task / "schedstat").read_text().split()[0]) for task in tasks.iterdir())

    def play(self, board, nodes):
        if nodes not in SUPPORTED_NODES or board.chess960:
            raise ValueError("Unapproved local Stockfish configuration")
        started = monotonic()
        cpu = self.cpu_ns()
        # A new game token sends ucinewgame before each decision, clearing accumulated hash.
        action = self.engine.play(board, chess.engine.Limit(nodes=nodes), game=object(),
                                  info=chess.engine.INFO_BASIC | chess.engine.INFO_SCORE)
        if action.move not in board.legal_moves:
            raise ValueError("Stockfish returned an illegal move")
        info = action.info
        used = info["nodes"]
        score = info["score"].pov(board.turn)
        return {"uci":action.move.uci(),"requested_nodes":nodes,"nodes":used,"depth":info["depth"],
                "wall_s":monotonic()-started,"cpu_s":(self.cpu_ns()-cpu)/1e9,
                "mate_in":score.mate(),"score_cp":score.score(),"uci_search_s":info["time"]}


def trusted_engine():
    cache=globals().get("_engine")
    if cache is None:
        cache=Stockfish(os.environ.get("CHESS_S2_ENGINE", ENGINE))
        globals()["_engine"]=cache
        register(cache.close)
    return cache
