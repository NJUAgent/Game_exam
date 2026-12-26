"""Start a controller in a read-only filesystem with no process or network access."""
import ctypes as c
import errno
import json
import os
import resource
import sys

ROOT = "/opt/runner"


def restrict():
    # Load before chroot. The jail contains only the public SDK, Python and runtime libraries.
    lib = c.CDLL("libseccomp.so.2")
    lib.seccomp_init.restype = c.c_void_p
    lib.seccomp_rule_add.argtypes = [c.c_void_p, c.c_uint32, c.c_int, c.c_uint]
    lib.seccomp_load.argtypes = [c.c_void_p]
    os.chroot(ROOT)
    os.chdir("/entry")
    os.setgroups([])
    os.setgid(65534)
    os.setuid(65534)
    for what, cap in [(resource.RLIMIT_AS, 1536 << 20), (resource.RLIMIT_NOFILE, 64),
                      (resource.RLIMIT_CORE, 0), (resource.RLIMIT_CPU, 15)]:
        resource.setrlimit(what, (cap, cap))
    ctx = lib.seccomp_init(0x00050000 | errno.EPERM)
    if not ctx:
        raise RuntimeError("seccomp init")
    names = """read write close fstat newfstatat lseek mmap mprotect munmap mremap brk
        rt_sigaction rt_sigprocmask rt_sigreturn sigaltstack getpid gettid getppid
        getuid geteuid getgid getegid getgroups fcntl dup dup2 dup3 ioctl readv writev
        pread64 stat lstat open openat getcwd chdir access faccessat readlink readlinkat
        getdents64 statx statfs fstatfs madvise getrandom clock_gettime gettimeofday
        clock_getres clock_nanosleep nanosleep time times getrusage uname sysinfo
        sched_getaffinity sched_yield futex restart_syscall poll ppoll pselect6 select
        exit exit_group"""
    for name in names.split():
        nr = lib.seccomp_syscall_resolve_name(name.encode())
        if nr < 0 or lib.seccomp_rule_add(ctx, 0x7fff0000, nr, 0):
            raise RuntimeError("seccomp rule " + name)
    if lib.seccomp_load(ctx):
        raise RuntimeError("seccomp load")


def attrs(value):
    from types import SimpleNamespace
    if isinstance(value, dict):
        return SimpleNamespace(**{k: attrs(v) for k, v in value.items()})
    return value


def run():
    stream = os.fdopen(os.dup(1), "wb", buffering=0)
    os.dup2(2, 1)
    restrict()
    import numpy as np
    from lsy_drone_racing.control import Controller
    import inspect
    import importlib

    def send(value):
        stream.write(json.dumps(value, allow_nan=False).encode() + b"\n")

    send("ready")
    sys.path.insert(0, "/entry")
    for line in sys.stdin.buffer:
        msg = json.loads(line)
        if msg["op"] == "end":
            controller.episode_callback()
            controller.episode_reset()
            send("done")
            return
        obs = {k: np.asarray(v, dtype=np.float32 if k in
               ("pos", "vel", "quat", "ang_vel", "gates_pos", "gates_quat", "obstacles_pos")
               else None) for k, v in msg["obs"].items()}
        if msg["op"] == "start":
            module = importlib.import_module("controller")
            cls, = [obj for _, obj in inspect.getmembers(module, inspect.isclass)
                    if obj.__module__ == "controller" and issubclass(obj, Controller)]
            controller = cls(obs, {}, attrs(msg["config"]))
            send("loaded")
            continue
        if msg["op"] == "feedback":
            stop = controller.step_callback(action, obs, msg["reward"], msg["terminated"],
                                            msg["truncated"], {})
            if not isinstance(stop, (bool, np.bool_)):
                raise TypeError("step_callback must return a boolean")
            send(bool(stop))
        else:
            action = np.asarray(controller.compute_control(obs, {}))
            if action.shape != (16,) or action.dtype.kind not in "iuf":
                raise ValueError("bad action")
            action = action.astype(np.float32)
            send(action.tolist())


if __name__ == "__main__":
    run()
