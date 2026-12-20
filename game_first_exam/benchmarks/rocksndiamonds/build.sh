#!/bin/sh
set -eu
# Run in a private checkout of the headless engine.
cp "$1" src/ai/controller/default/default.cpp
python3 - <<'PY'
from pathlib import Path
def edit(path, old, new):
    file = Path("src/ai") / path
    text = file.read_text()
    assert old in text
    file.write_text(text.replace(old, new))

edit("include/controller_listing.h", "CONTROLLER_SIMPLE_PATHING}", "CONTROLLER_SIMPLE_PATHING, CONTROLLER_PIPE}")
edit("include/controller_listing.h", '"simple_pathing"}', '"simple_pathing", "pipe"}')
edit("controller/controller.cpp", "controller == CONTROLLER_DEFAULT)", "controller == CONTROLLER_DEFAULT || controller == CONTROLLER_PIPE)")
edit("include/engine_types.h", "std::size_t", "size_t")
edit("util/rng.cpp", "std::chrono::high_resolution_clock::now().time_since_epoch().count()", "42")
for name, result in [("Solved", "WIN"), ("Failed", "LOSS")]:
    hook = "void Controller::handleLevel" + name + "() {"
    edit("controller/controller.cpp", hook, hook + '\n    std::cout << "' + result + '" << std::endl;')
PY
cmake -S . -B build -DCMAKE_BUILD_TYPE=Release
cmake --build build --target rocksndiamonds_headless -j 3
