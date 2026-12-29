"""Trusted Stockfish lifecycle telemetry for an independent local candidate."""
import asyncio
from contextlib import contextmanager
import json
import os
from pathlib import Path
from time import monotonic

import chess.engine

from legacy_stockfish_policy import ENGINE, POLICY_PREFIX, Stockfish as FrozenStockfish


UCI_TIMEOUT = 1.8
_engine = None


def record(phase, started, status, **detail):
    if destination := os.environ.get("CHESS_S2_PHASE_LOG"):
        event = {"phase": phase, "status": status, "elapsed_seconds": round(monotonic() - started, 6), **detail}
        with Path(destination).open("a", encoding="utf-8") as stream:
            stream.write(json.dumps(event, separators=(",", ":")) + "\n")


@contextmanager
def phase(name, **detail):
    start = monotonic()
    record(name, start, "begin", **detail)
    try:
        yield
    except TimeoutError as error:
        record(name, start, "timeout", **detail)
        raise TimeoutError(f"trusted Stockfish {name} timed out") from error
    except Exception as error:
        record(name, start, "error", exception=type(error).__name__, **detail)
        raise
    else:
        record(name, start, "ok", **detail)


class NodeBoundEngine(chess.engine.SimpleEngine):
    def _timeout_for(self, limit):
        if limit is not None and limit.nodes is not None and limit.time is None:
            # Bound the host wait without adding a UCI movetime limit.
            return self.timeout
        return super()._timeout_for(limit)


def open_reaped_uci(binary):
    async def background(future):
        transport, protocol = await chess.engine.UciProtocol.popen(binary)
        engine = NodeBoundEngine(transport, protocol, timeout=UCI_TIMEOUT)
        try:
            await asyncio.wait_for(protocol.initialize(), UCI_TIMEOUT)
        except Exception:
            # Keep the event loop alive until the failed startup's child is reaped.
            transport.close()
            await asyncio.wait_for(asyncio.shield(protocol.returncode), UCI_TIMEOUT)
            raise
        future.set_result(engine)
        try:
            engine.returncode.set_result(await protocol.returncode)
        finally:
            engine.close()
        await engine.shutdown_event.wait()

    return chess.engine.run_in_background(background, name="trusted Stockfish UCI")


class Stockfish(FrozenStockfish):
    def __init__(self, binary=ENGINE):
        self.aborted = False
        with phase("uci_initialize"):
            self.engine = open_reaped_uci(binary)
        try:
            with phase("identify"):
                if "17.1" not in self.engine.id.get("name", ""):
                    raise ValueError("Unexpected trusted Stockfish release")
            with phase("configure"):
                self.engine.configure({"Threads": 1, "Hash": 16, "SyzygyPath": "<empty>",
                                       "Skill Level": 20, "UCI_LimitStrength": False})
            with phase("isready"):
                self.engine.ping()
        except Exception as failure:
            self.abort_after(failure)
            raise

    def abort(self):
        if not self.aborted:
            with phase("transport_close"):
                self.engine.close()
                self.engine.returncode.result(timeout=UCI_TIMEOUT)
            self.aborted = True

    def abort_after(self, failure):
        try:
            self.abort()
        except Exception as cleanup:
            failure.add_note(f"UCI transport cleanup failed: {type(cleanup).__name__}")

    def close(self):
        if not self.aborted:
            try:
                with phase("quit"):
                    self.engine.quit()
            except Exception as failure:
                self.abort_after(failure)
                raise

    def play(self, board, nodes):
        try:
            with phase("search", before_ply=board.ply(), requested_nodes=nodes):
                return super().play(board, nodes)
        except TimeoutError as failure:
            self.abort_after(failure)
            raise


def trusted_engine():
    global _engine
    if _engine is None:
        _engine = Stockfish(os.environ.get("CHESS_S2_ENGINE", ENGINE))
    return _engine


def close_trusted_engine():
    global _engine
    if _engine is not None:
        engine, _engine = _engine, None
        engine.close()
