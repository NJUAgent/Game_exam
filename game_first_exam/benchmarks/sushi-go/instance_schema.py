from pathlib import Path
from runpy import run_path

# Bundled sibling in sim/verifier, trusted source in the host checkout.
shared = Path(__file__).with_name("tag_schema.py")
tag = run_path(str(shared if shared.is_file() else shared.parent.parent / "tabletopgames/tag_schema.py"))
SCHEMA_VERSION, FIELDS, METRICS, PROFILES, REDUCERS = tag["DECLARATION"]

BENCHMARK = "sushi-go"


def validate(instance):
    tag["validate_profile"](instance, "SushiGo", {
        "duel": (2, 0, 128, 160, 41),
        "draft": (3, 1, 384, 160, 41),
        "full-table": (5, 2, 768, 160, 42),
    })
