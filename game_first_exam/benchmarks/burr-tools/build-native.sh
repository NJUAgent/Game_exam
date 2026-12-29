#!/bin/sh
set -eu
mkdir -p /tmp/burr-src /tmp/manifold-src /opt/burr-tools
tar -xzf "$1" -C /tmp/burr-src --strip-components=1
tar -xzf "$2" -C /tmp/manifold-src --strip-components=1
patch --batch --forward --fuzz=0 -d /tmp/burr-src -p1 -i "$(dirname "$(realpath "$0")")/path-witness.patch"
cmake -S "$(dirname "$0")" -B /tmp/burr-build -DCMAKE_BUILD_TYPE=Release \
  -DBURR_SOURCE=/tmp/burr-src -DMANIFOLD_SOURCE=/tmp/manifold-src
cmake --build /tmp/burr-build --parallel 3
install /tmp/burr-build/burr-bridge /opt/burr-tools/
install -m 644 /tmp/burr-src/examples/PelikanBurr.xmpuzzle /tmp/burr-src/examples/Burr-Glar.xmpuzzle \
  /tmp/burr-src/test/data/turning-disassembly.xmpuzzle \
  /tmp/burr-src/COPYING /tmp/burr-src/COPYRIGHT /opt/burr-tools/
install -m 644 /tmp/burr-src/examples/README /opt/burr-tools/examples-README
install -m 644 /tmp/manifold-src/LICENSE /opt/burr-tools/manifold-LICENSE
