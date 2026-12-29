"""Reuse native Chess and the frozen Research opening adapter for v0.2."""
from chess_native_adapter import Adapter as StandardAdapter
from chess_research_adapter import Adapter as ResearchAdapter
from opponent_policy import STOCKFISH_512


def Adapter(instance, assets=None):
    if instance["family"] == "standard-start":
        return StandardAdapter(instance, assets)
    if instance["opponent_policy"] == STOCKFISH_512:
        from stockfish_policy import trusted_engine
        trusted_engine()
    return ResearchAdapter(instance, assets)
