"""Allow outbound HTTP and the seat's local game socket, never a peer listener."""
import ctypes as c
import errno
import os
import socket
import sys


def restrict():
    lib = c.CDLL("libseccomp.so.2")
    lib.seccomp_init.argtypes = [c.c_uint32]
    lib.seccomp_init.restype = c.c_void_p
    lib.seccomp_release.argtypes = [c.c_void_p]
    lib.seccomp_load.argtypes = [c.c_void_p]
    lib.seccomp_syscall_resolve_name.argtypes = [c.c_char_p]
    lib.seccomp_rule_add_array.argtypes = [c.c_void_p, c.c_uint32, c.c_int, c.c_uint, c.c_void_p]

    class Comparison(c.Structure):
        _fields_ = [("arg", c.c_uint), ("op", c.c_uint), ("a", c.c_uint64), ("b", c.c_uint64)]

    if c.CDLL(None).prctl(38, 1, 0, 0, 0) != 0:
        raise RuntimeError("Cannot set no_new_privs")
    ctx = lib.seccomp_init(0x7fff0000)
    if not ctx:
        raise RuntimeError("Missing syscall isolation")
    try:
        def deny(name, *conditions):
            nr = lib.seccomp_syscall_resolve_name(name)
            rules = (Comparison * len(conditions))(*conditions)
            if nr < 0 or lib.seccomp_rule_add_array(ctx, 0x00050000 | errno.EPERM, nr, len(rules), rules):
                raise RuntimeError("Cannot isolate role traffic")

        # Outgoing TCP remains available to the native Harbor Codex CLI. No listener or
        # non-stream IP channel can be created by either untrusted seat or its children.
        for syscall in (b"listen", b"io_uring_setup"):
            deny(syscall)
        for family in (socket.AF_INET, socket.AF_INET6):
            for kind in (socket.SOCK_DGRAM, socket.SOCK_RAW, socket.SOCK_SEQPACKET, 6):
                deny(b"socket", Comparison(0, 4, family, 0), Comparison(1, 7, 0xf, kind))
        if lib.seccomp_load(ctx):
            raise RuntimeError("Cannot enforce role isolation")
    finally:
        lib.seccomp_release(ctx)


if __name__ == "__main__":
    # glibc DNS over TCP on Docker's embedded resolver.
    os.environ["RES_OPTIONS"] = "use-vc"
    restrict()
    os.execvp(sys.argv[1], sys.argv[1:])
