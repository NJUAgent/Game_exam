"""Independently verify the frozen native trace and trusted admission timestamps."""
import json
import os
from pathlib import Path

from chess_native_metrics import validate_metrics as validate_standard
from chess_research_metrics import validate_metrics as validate_research
from clock import TRACE, verify_admission
from stockfish_policy import close_trusted_engine


def validate_metrics(final, instance):
    rows = [json.loads(row) for row in (Path(os.environ["CHESS_CLOCK_DIR"]) / TRACE).read_bytes().splitlines()]
    verify_admission(rows, final)
    if instance["initialization_policy"] == "native-start-v1":
        validate_standard(final, instance)
    elif instance["initialization_policy"] == "native-eight-ply-v1":
        try:
            validate_research(final, instance)
        finally:
            close_trusted_engine()
    else:
        raise ValueError("unsupported Chess initialization policy")
