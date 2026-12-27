#!/bin/sh
set -eu
cd /tmp/pingus-0.7.6
cp /srv/bridge.hpp src/pingus/
sed -i '/^#include "pingus\/pingus_main.hpp"/a #include "bridge.hpp"' src/pingus/pingus_main.cpp
sed -i '/^PingusMain::start_game ()/ {n; a\  run_exam(cmd_options.rest.get()); return;
}' src/pingus/pingus_main.cpp
scons -j4 CXXFLAGS=-O1
install -m755 build/pingus /usr/local/bin/exam-pingus
