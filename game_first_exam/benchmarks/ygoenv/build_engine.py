"""Build the Python extension from the same source as the Python front-end.

The v0.1 prebuilt extension aborts on MSG_ANNOUNCE_CARD. The pinned
source contains the upstream handler. No card scripts or decks are changed.
"""
from pathlib import Path
import subprocess
import sysconfig

from install_engine import root, source, install

install()

# Versions follow the upstream xmake.lua and repo/packages/y/ygopro-core.
source('Fluorohydride/ygopro-core', 'f96929650ff8685b82fd48670126eae406366734', 'ygopro-core',
       '2990e2f0fbd5c80be36d10982e6ef9f5f3a2fd1bfc5f1e63efa1b67545330e52')
source('fmtlib/fmt', '10.2.1', 'fmt',
       '1250e4cc58bf06ee631567523f48848dc4596133e163f02615c97f78bab6c811')
source('SRombauts/SQLiteCpp', '3.2.1', 'SQLiteCpp',
       '70c67d5680c47460f82a7abf8e6b0329bf2fb10795a982a6d8abc06adb42d693')
source('martinus/unordered_dense', 'v4.4.0', 'unordered_dense',
       '3976399793e8cb4db1409ce15610fbd9e5e406ced4745f262d393a9311efbd88')
Path('concurrentqueue').mkdir()
source('cameron314/concurrentqueue', 'v1.0.4', 'concurrentqueue/moodycamel',
       '87fbc9884d60d0d4bf3462c18f4c0ee0a9311d0519341cac7cbd361c885e5281')
source('pybind/pybind11', 'v2.13.6', 'pybind11',
       'e08cb87f4773da97fa7b5f035de8763abc656d87d5773e62f6da0587d1f0ec20')

module = root / 'ygoenv/ygoenv/ygopro'
inputs = [module / 'ygopro.cpp', *sorted(Path('ygopro-core').glob('*.cpp')),
          Path('fmt/src/format.cc'), *sorted(Path('SQLiteCpp/src').glob('*.cpp'))]
subprocess.run([
    'g++', '-shared', '-std=c++17', '-O1', '-DNDEBUG', '-fPIC', '-fvisibility=hidden', '-s',
    '-I.', '-I' + str(root / 'ygoenv'), '-I' + sysconfig.get_path('include'),
    '-I/usr/include/lua5.4', '-ISQLiteCpp/include', '-Ipybind11/include',
    '-Ifmt/include', '-Iunordered_dense/include', *inputs,
    '-lglog', '-lsqlite3', '-llua5.4', '-pthread', '-o', module / 'ygopro_ygoenv.so',
], check=True)
