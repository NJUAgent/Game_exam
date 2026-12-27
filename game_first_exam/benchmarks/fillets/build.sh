#!/bin/sh
set -eu
cd /tmp/fillets-ng-1.0.1
cp /srv/bridge.hpp src/level/
sed -i 's/| arm-\*/| aarch64-* | arm-*/' "$(find . -name config.sub -print -quit)"
sed -i '/void saveUndo(/a\        void runExam();' src/level/Level.h
printf '\n#include "bridge.hpp"\n' >>src/level/Level.cpp
sed -i '/^    m_levelScript->scriptInclude(m_datafile);/a\    if (!isUndoing()) runExam();' src/level/Level.cpp
LUA_CFLAGS=-I/usr/include/lua5.1 LUA_LIBS=-llua5.1 CXXFLAGS='-O1 -std=gnu++11' ./configure --build="$(uname -m)-unknown-linux-gnu"
make -j4
install -m755 src/game/fillets /usr/local/bin/exam-fillets
