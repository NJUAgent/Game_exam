"""Keep the shipped practice SDK in the practice seed namespace."""
from pathlib import Path
import sys

from practice import PRACTICE_STOP

header = Path(sys.argv[1])
text = header.read_text()
entry = "inline Layout generate_map(uint64_t seed, int style, const Params& P) {"
if text.count(entry) != 1:
    raise ValueError("native generator entry changed")
guard = f'\n    if (seed >= {PRACTICE_STOP}ULL) throw "seed outside the practice range";'
header.write_text(text.replace(entry, entry + guard, 1))
