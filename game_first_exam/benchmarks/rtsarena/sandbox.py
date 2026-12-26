"""One isolated QuickJS context per seat, per game. No Python callbacks."""

import json
import resource
import re
import sys

import quickjs

resource.setrlimit(resource.RLIMIT_AS, (192 << 20, 192 << 20))
vm = quickjs.Context()
vm.set_memory_limit(64 << 20)
vm.set_max_stack_size(512 << 10)
vm.set_time_limit(0.20)
vm.eval("delete globalThis.Date; delete Math.random")
try:
    source = json.loads(input())
    if not re.search(r"\bexport\s+function\s+decide\s*\(", source):
        raise ValueError()
    vm.module(source + "\n;globalThis.__policy = decide;")
    if not vm.eval("typeof __policy === 'function'"):
        raise ValueError()
    print("true", flush=True)
    vm.set_time_limit(0.020)
    for line in sys.stdin:
        result = vm.eval("JSON.stringify(__policy(..." + line.strip() + "))")
        if not isinstance(result, str) or len(result.encode()) > 65536:
            raise ValueError()
        commands = json.loads(result)
        if not isinstance(commands, list):
            raise ValueError()
        print(json.dumps(commands, ensure_ascii=True, allow_nan=False), flush=True)
except (Exception, MemoryError):
    print("null", flush=True)
