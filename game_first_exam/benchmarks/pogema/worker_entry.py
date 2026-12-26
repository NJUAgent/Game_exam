"""Apply kernel restrictions before loading the policy interpreter or accepting a role input."""
import ctypes as c
import errno
import os
import socket


class ArgCompare(c.Structure):
    _fields_ = [('arg', c.c_uint), ('op', c.c_uint), ('a', c.c_uint64), ('b', c.c_uint64)]


def restrict():
    if os.geteuid() == 0:
        raise RuntimeError('role worker must run as an unprivileged user')
    libc = c.CDLL(None, use_errno=True)
    # PR_SET_NO_NEW_PRIVS and seccomp both persist across fork and exec.
    if libc.prctl(38, 1, 0, 0, 0) != 0:
        raise OSError(c.get_errno(), 'PR_SET_NO_NEW_PRIVS')
    lib = c.CDLL('libseccomp.so.2')
    lib.seccomp_init.argtypes = [c.c_uint32]
    lib.seccomp_init.restype = c.c_void_p
    lib.seccomp_rule_add_array.argtypes = [c.c_void_p, c.c_uint32, c.c_int, c.c_uint, c.POINTER(ArgCompare)]
    lib.seccomp_syscall_resolve_name.argtypes = [c.c_char_p]
    lib.seccomp_load.argtypes = lib.seccomp_release.argtypes = [c.c_void_p]
    ctx = lib.seccomp_init(0x7fff0000)  # SCMP_ACT_ALLOW
    if not ctx:
        raise RuntimeError('seccomp initialization failed')
    try:
        for name in ('socket', 'socketpair', 'io_uring_setup'):
            nr = lib.seccomp_syscall_resolve_name(name.encode())
            if nr < 0:
                raise RuntimeError('unsupported syscall table')
            cmp = ArgCompare(0, 1, socket.AF_UNIX, 0)  # SCMP_CMP_NE
            local = name != 'io_uring_setup'
            if lib.seccomp_rule_add_array(ctx, 0x00050000 | errno.EPERM, nr, int(local),
                                          c.byref(cmp) if local else None) != 0:
                raise RuntimeError('failed to install socket restrictions')
        if lib.seccomp_load(ctx) != 0:
            raise RuntimeError('kernel rejected worker restrictions')
    finally:
        lib.seccomp_release(ctx)


if __name__ == '__main__':
    restrict()
    import runpy
    runpy.run_path('/opt/worker.py', run_name='__main__')
