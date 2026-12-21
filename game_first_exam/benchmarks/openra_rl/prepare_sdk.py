"""Remove the upstream live agent's strategy handouts from the two controller-facing images."""
from pathlib import Path
import sysconfig


def prepare(package):
    # Keep the native lookup API. With no profiles the SDK uses its normal unknown-opponent path.
    intel = package / "opponent_intel.py"
    source = intel.read_text(encoding="utf-8")
    start = source.index("AI_PROFILES: dict[str, dict] = {")
    end = source.index("\n}", start) + 2
    intel.write_text(source[:start] + "AI_PROFILES: dict[str, dict] = {}" + source[end:], encoding="utf-8")
    for cached in (package / "__pycache__").glob("opponent_intel.*.pyc"):
        cached.unlink()
    for name in ("default.txt", "default_prompts.yaml"):
        path = package / "prompts" / name
        if not path.is_file():
            raise FileNotFoundError(path)
        path.write_text("", encoding="utf-8")


if __name__ == "__main__":
    for root in (Path("/app"), Path(sysconfig.get_path("purelib"))):
        prepare(root / "openra_env")
