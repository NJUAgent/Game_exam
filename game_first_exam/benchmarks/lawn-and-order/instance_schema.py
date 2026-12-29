from pathlib import Path
from runpy import run_path

# Bundled sibling in sim/verifier, trusted source in the host checkout.
shared = Path(__file__).with_name("tag_schema.py")
tag = run_path(str(shared if shared.is_file() else shared.parent.parent / "tabletopgames/tag_schema.py"))
SCHEMA_VERSION, FIELDS, METRICS, PROFILES, REDUCERS = tag["DECLARATION"]

BENCHMARK = "lawn-and-order"


def validate(instance):
    tag["validate_profile"](instance, "LawnAndOrder", {
        "duel": (2, 0, 128, 160, 41),
        "neighborhood": (4, 1, 384, 160, 41),
        "full-committee": (6, 2, 768, 160, 45),
    })
