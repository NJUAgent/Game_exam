"""Disable network creation before grading. The worker inherits just its existing Unix listener."""
import ctypes as c
import errno


def restrict_network():
    # libseccomp defaults to killing foreign syscall architectures. Fail closed on setup errors.
    lib = c.CDLL("libseccomp.so.2")
    lib.seccomp_init.argtypes = [c.c_uint32]
    lib.seccomp_init.restype = c.c_void_p
    lib.seccomp_release.argtypes = [c.c_void_p]
    lib.seccomp_load.argtypes = [c.c_void_p]
    lib.seccomp_syscall_resolve_name.argtypes = [c.c_char_p]
    lib.seccomp_rule_add_array.argtypes = [c.c_void_p, c.c_uint32, c.c_int, c.c_uint, c.c_void_p]

    allow, denied = 0x7fff0000, 0x00050000 | errno.EPERM
    ctx = lib.seccomp_init(allow)
    if not ctx:
        raise RuntimeError("Missing syscall isolation")
    try:
        for name in (b"socket", b"connect", b"io_uring_setup"):
            nr = lib.seccomp_syscall_resolve_name(name)
            if nr < 0 or lib.seccomp_rule_add_array(ctx, denied, nr, 0, None):
                raise RuntimeError("Cannot prepare offline policy")
        if lib.seccomp_load(ctx):
            raise RuntimeError("Cannot enforce offline policy")
    finally:
        lib.seccomp_release(ctx)
