#!/bin/sh
set -eu

archive=$1
src=/tmp/katomic-source
mkdir -p "$src" /opt/katomic/share/katomic/pics /opt/katomic/share/katomic/levels
tar -xzf "$archive" --strip-components=1 -C "$src"
# Let the bridge select an atom and advance the normal Qt timeline.
sed -i '/^    void drawForeground/i\    friend class GameExamBridge;' "$src/src/playfield.h"
cmake -S "$(dirname "$0")" -B /tmp/katomic-build -DCMAKE_BUILD_TYPE=Release -DKATOMIC_SOURCE="$src"
cmake --build /tmp/katomic-build --parallel 2
install /tmp/katomic-build/katomic-bridge /opt/katomic/
install -m 644 "$src/src/default_theme.svgz" /opt/katomic/share/katomic/pics/
install -m 644 "$src/levels/default_levels.dat" /opt/katomic/share/katomic/levels/
cp -r "$src/LICENSES" /opt/katomic/
