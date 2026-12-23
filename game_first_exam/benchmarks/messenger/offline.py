"""Disable network creation before grading. The worker inherits just its existing Unix listener."""
import ctypes as c
import errno
import socket


def restrict_network(*, simulator=False):
    # libseccomp defaults to killing foreign syscall architectures. Fail closed on setup errors.
    lib = c.CDLL("libseccomp.so.2")
    lib.seccomp_init.argtypes = [c.c_uint32]
    lib.seccomp_init.restype = c.c_void_p
    lib.seccomp_release.argtypes = [c.c_void_p]
    lib.seccomp_load.argtypes = [c.c_void_p]
    lib.seccomp_syscall_resolve_name.argtypes = [c.c_char_p]
    lib.seccomp_rule_add_array.argtypes = [c.c_void_p, c.c_uint32, c.c_int, c.c_uint, c.c_void_p]

    class Comparison(c.Structure):
        _fields_ = [("arg", c.c_uint), ("op", c.c_uint), ("a", c.c_uint64), ("b", c.c_uint64)]

    allow, denied = 0x7fff0000, 0x00050000 | errno.EPERM
    ctx = lib.seccomp_init(allow)
    if not ctx:
        raise RuntimeError("Missing syscall isolation")
    try:
        # The trusted simulator needs a local socket to contact the worker.
        for name in ([b"socket", b"io_uring_setup"] if simulator else [b"socket", b"connect", b"io_uring_setup"]):
            nr = lib.seccomp_syscall_resolve_name(name)
            arg = Comparison(0, 1, socket.AF_UNIX, 0) if simulator and name == b"socket" else None  # SCMP_CMP_NE
            if nr < 0 or lib.seccomp_rule_add_array(ctx, denied, nr, int(arg is not None), c.byref(arg) if arg else None):
                raise RuntimeError("Cannot prepare offline policy")
        if lib.seccomp_load(ctx):
            raise RuntimeError("Cannot enforce offline policy")
    finally:
        lib.seccomp_release(ctx)
