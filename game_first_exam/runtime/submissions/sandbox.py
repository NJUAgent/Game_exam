"""Linux bot processes: distinct UIDs, bounded resources, no child processes/network.

The trusted referee stays root. Compilers and submitted executables never do.
This is a process boundary inside Harbor's separate, offline verifier container.
"""
import ctypes
import errno
import os
import resource
import shutil
import signal
import subprocess
import sys
from pathlib import Path


class SubmissionError(Exception):
    pass


def limits(uid, *, compiling=False):
    os.setgroups([])
    os.setgid(uid)
    os.setuid(uid)
    resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
    requested = (768 if compiling else 512)*1024**2
    inherited = resource.getrlimit(resource.RLIMIT_AS)[1]
    memory = min(requested,inherited) if inherited != resource.RLIM_INFINITY else requested
    resource.setrlimit(resource.RLIMIT_AS, (memory,memory))
    resource.setrlimit(resource.RLIMIT_FSIZE, (16*1024**2, 16*1024**2))
    resource.setrlimit(resource.RLIMIT_NOFILE, (64, 64))
    resource.setrlimit(resource.RLIMIT_CPU, (90 if compiling else 60, 91 if compiling else 61))
    resource.setrlimit(resource.RLIMIT_NPROC, (16 if compiling else 1, 16 if compiling else 1))
    libc = ctypes.CDLL(None, use_errno=True)
    if libc.prctl(38, 1, 0, 0, 0) != 0:
        raise OSError(ctypes.get_errno(), 'PR_SET_NO_NEW_PRIVS')


def restrict_bot():
    library = ctypes.CDLL('libseccomp.so.2', use_errno=True)
    library.seccomp_init.argtypes = [ctypes.c_uint32]
    library.seccomp_init.restype = ctypes.c_void_p
    library.seccomp_syscall_resolve_name.argtypes = [ctypes.c_char_p]
    library.seccomp_rule_add.argtypes = [ctypes.c_void_p,ctypes.c_uint32,ctypes.c_int,ctypes.c_uint]
    library.seccomp_load.argtypes = [ctypes.c_void_p]
    library.seccomp_release.argtypes = [ctypes.c_void_p]
    ctx = library.seccomp_init(0x7fff0000)  # allow, with explicit prohibited operations
    if not ctx:
        raise RuntimeError('seccomp initialization failed')
    try:
        for name in ('fork','vfork','clone','clone3','socket','socketpair','connect','ptrace',
                     'process_vm_readv','process_vm_writev','kill','tkill','tgkill','unshare','setns'):
            number = library.seccomp_syscall_resolve_name(name.encode())
            if number >= 0 and library.seccomp_rule_add(ctx, 0x00050000 | errno.EPERM, number, 0):
                raise RuntimeError('seccomp rule failed: '+name)
        if library.seccomp_load(ctx):
            raise RuntimeError('seccomp load failed')
    finally:
        library.seccomp_release(ctx)


class Sandbox:
    def __init__(self, root):
        if os.geteuid() != 0 or sys.platform != 'linux':
            raise RuntimeError('bot verifier requires its root Linux container')
        self.root = Path(root).resolve()
        self.root.mkdir(parents=True, exist_ok=True)
        self.root.chmod(0o711)
        self.uids = set()

    def compile(self, source, label):
        uid = 60000 + len(self.uids)
        self.uids.add(uid)
        build = self.root / (label+'-build')
        build.mkdir();build.chmod(0o700);os.chown(build,uid,uid)
        cpp = build/'bot.cpp';shutil.copyfile(source,cpp);os.chown(cpp,uid,uid)
        try:
            result = subprocess.run(['g++','-O2','-std=c++20','-fmax-errors=5','-fno-diagnostics-show-caret',str(cpp),'-o',str(build/'bot')],
                cwd=build, capture_output=True, timeout=100, preexec_fn=lambda: limits(uid,compiling=True))
        except subprocess.TimeoutExpired as exc:
            raise SubmissionError('C++ compilation exceeded 100 seconds') from exc
        if result.returncode:
            raise SubmissionError('C++ compilation failed: '+result.stderr.decode(errors='replace')[-4000:])
        frozen = self.root / (label+'-bin');frozen.mkdir();frozen.chmod(0o755)
        executable = frozen/'bot';shutil.copyfile(build/'bot',executable);executable.chmod(0o555)
        cwd = self.root/(label+'-work');cwd.mkdir();cwd.chmod(0o700);os.chown(cwd,uid,uid)
        launcher = self.root/(label+'-launch')
        launcher.write_text('#!'+sys.executable+'\nimport os\nos.execv('+repr(sys.executable)+', '+repr([sys.executable,str(Path(__file__).resolve()),'run',str(uid),str(cwd),str(executable)])+')\n')
        launcher.chmod(0o755)
        return launcher

    def close(self):
        for entry in Path('/proc').iterdir():
            if not entry.name.isdigit():continue
            try:
                uid = int(next(line for line in (entry/'status').read_text().splitlines() if line.startswith('Uid:')).split()[1])
                if uid in self.uids:os.kill(int(entry.name),signal.SIGKILL)
            except (OSError,StopIteration):pass


if __name__ == '__main__':
    if len(sys.argv) != 5 or sys.argv[1] != 'run':
        raise SystemExit('private bot launcher only')
    _,_,uid,cwd,executable = sys.argv
    limits(int(uid));os.chdir(cwd);restrict_bot()
    os.execv(executable,[executable])
