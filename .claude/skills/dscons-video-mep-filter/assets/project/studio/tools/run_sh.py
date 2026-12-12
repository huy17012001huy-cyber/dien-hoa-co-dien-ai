"""Run one of the project's .sh scripts with Git Bash from any shell (PowerShell too), with the Python running this
first on PATH, so the script's `python` is the skills' Python.

    python studio/tools/run_sh.py studio/tools/render_queue.sh l1-wide.html:20-phim-dai.spec.json
    python tools/run_sh.py WORKERS=1 tools/blender/combined.sh          (from studio/)

NAME=value words before the script are set for it (what `WORKERS=1 sh x.sh` does in bash). Git Bash, not the `bash`
PowerShell finds first: on Windows that is often WSL's, which sees neither Windows' Python nor these paths.
VMEP_BASH points at another bash.exe. Git Bash is found by git_bash.py beside this file, the same file the machine
check of the edit-video skill uses.
"""
import os, re, subprocess, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from git_bash import git_bash   # noqa: E402

ASSIGN = re.compile(r'[A-Za-z_][A-Za-z0-9_]*=')


def split_args(argv):
    """(variables to set, script, its arguments); script is None when no .sh is given."""
    env, rest = {}, list(argv)
    while rest and ASSIGN.match(rest[0]):
        name, value = rest.pop(0).split('=', 1)
        env[name] = value
    if not rest or not rest[0].endswith('.sh'):
        return env, None, rest
    return env, rest[0], rest[1:]


def main(argv=None):
    env_add, script, args = split_args(sys.argv[1:] if argv is None else argv)
    if not script:
        sys.exit(__doc__)
    if not os.path.isfile(script):
        sys.exit(f'no such script: {script} (paths are from the folder you run this in)')
    bash = git_bash()
    if not bash:
        sys.exit('Git Bash not found: install Git for Windows, or set VMEP_BASH to its bin\\bash.exe')
    env = dict(os.environ, **env_add)
    env['PATH'] = os.path.dirname(os.path.abspath(sys.executable)) + os.pathsep + env.get('PATH', '')
    try:
        return subprocess.call([bash, script, *args], env=env)
    except OSError as e:
        sys.exit(f'could not start {bash}: {e}')


if __name__ == '__main__':
    for _s in (sys.stdout, sys.stderr):   # ✓, ✗, Vietnamese and paths on any console code page, piped or not
        getattr(_s, 'reconfigure', lambda **k: None)(encoding='utf-8', errors='replace')
    sys.exit(main())
