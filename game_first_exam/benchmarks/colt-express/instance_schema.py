from pathlib import Path
from runpy import run_path

# Bundled sibling in sim/verifier, trusted source in the host checkout.
shared = Path(__file__).with_name("tag_schema.py")
tag = run_path(str(shared if shared.is_file() else shared.parent.parent / "tabletopgames/tag_schema.py"))
SCHEMA_VERSION, FIELDS, METRICS, PROFILES, REDUCERS = tag["DECLARATION"]

BENCHMARK = "colt-express"


def validate(instance):
    tag["validate_profile"](instance, "ColtExpress", {
        "duel": (2, 0, 96, 250, 41),
        "heist": (4, 1, 768, 250, 41),
        "crowded-train": (6, 2, 512, 250, 41),
    })
