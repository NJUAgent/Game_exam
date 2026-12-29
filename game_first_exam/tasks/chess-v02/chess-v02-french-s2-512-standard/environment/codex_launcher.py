"""Constrain the fixed Harbor 0.31.0 Codex command before starting the original CLI."""

import os
import shutil
import subprocess
import sys
from pathlib import Path

PACKAGE = Path('/opt/chess')
BINARY = str(PACKAGE / 'codex')
STATE = Path('/run/chess-private/codex-state')
HARBOR_HOME = Path('/installed-agent/codex-home')
HARBOR_ARGS = ['exec', '--dangerously-bypass-approvals-and-sandbox', '--skip-git-repo-check',
               '--model', 'deepseek-flash', '--json', '--enable', 'unified_exec',
               '-c', 'web_search=disabled', '--']


def main(args):
    if args == ['--version']:
        os.execv(BINARY, [BINARY, '--version'])
    STATE.write_text('failed\n')
    if len(args) != len(HARBOR_ARGS) + 1 or args[:-1] != HARBOR_ARGS:
        raise SystemExit('Chess requires the pinned Harbor Codex command')
    key = os.environ.get('OPENAI_API_KEY')
    if not key or os.environ.get('CODEX_HOME') != str(HARBOR_HOME):
        raise SystemExit('Chess requires the native API-key authentication profile')
    (HARBOR_HOME / 'auth.json').unlink(missing_ok=True)
    Path('/tmp/codex-secrets/auth.json').unlink(missing_ok=True)
    home = STATE.parent / 'codex-home'
    home.mkdir(mode=0o700)
    (HARBOR_HOME / 'sessions').mkdir(mode=0o700)
    (home / 'sessions').symlink_to(HARBOR_HOME / 'sessions', target_is_directory=True)
    shutil.copyfile(PACKAGE / 'codex.toml', home / 'config.toml')
    clean_env = {'PATH': '/usr/local/bin:/usr/bin:/bin', 'HOME': '/root',
                 'CODEX_HOME': str(home), 'LANG': 'C.UTF-8'}
    os.chdir('/app')
    # Check the sandbox without exposing the model key.
    subprocess.run([BINARY, 'sandbox', '-P', 'chess', '--', 'python3', '-I',
                    str(PACKAGE / 'sandbox_check.py')], env=clean_env, check=True, timeout=15)
    STATE.write_text('ready\n')
    clean_env['OPENAI_API_KEY'] = key
    command = [BINARY, 'exec', '--skip-git-repo-check', '--model', 'deepseek-flash', '--json',
               '--strict-config', '--enable', 'unified_exec', '--', args[-1]]
    result = subprocess.run(command, env=clean_env, check=False)
    if result.returncode:
        STATE.write_text('failed\n')
    return result.returncode


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
