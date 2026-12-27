"""Install an input/observation bridge without changing native game physics."""
from pathlib import Path
import sys
source=Path(sys.argv[1]) / "desktop_version/src/Input.cpp"
old=source.read_text()
start=old.index("void gameinput(void)")
offset=old.index("    game.press_map = false;",start)
source.write_text(old[:offset]+Path(__file__).with_name("input.inc").read_text()+old[offset:])
