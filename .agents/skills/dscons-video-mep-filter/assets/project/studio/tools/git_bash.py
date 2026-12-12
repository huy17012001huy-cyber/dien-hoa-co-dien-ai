"""Where Git for Windows' bash.exe is, for the render scripts (.sh). One file: check_machine.py imports it, and the
course 3 build copies this same file beside the project's studio/tools/run_sh.py.

PowerShell's `bash` is often WSL's, which sees neither Windows' Python nor its paths: it is never counted. VMEP_BASH
points at another bash.exe. Elsewhere than Windows: bash, else sh.
"""
import os, shutil


def candidates():
    """Folders that may be a Git for Windows install (each holds bin\\bash.exe when it is one)."""
    roots = []
    git = shutil.which('git')
    if git:   # <Git>\cmd\git.exe, <Git>\bin\git.exe, <Git>\mingw64\bin\git.exe or scoop's <scoop>\shims\git.exe
        here = os.path.dirname(git)
        roots += [os.path.dirname(here), os.path.dirname(os.path.dirname(here)),
                  os.path.join(os.path.dirname(here), 'apps', 'git', 'current')]
    for base in (os.environ.get('ProgramFiles'), os.environ.get('ProgramW6432'), os.environ.get('LOCALAPPDATA')):
        if base:
            roots += [os.path.join(base, 'Git'), os.path.join(base, 'Programs', 'Git')]
    # scoop, per user and global, when git is not on PATH
    for scoop in (os.environ.get('SCOOP'), os.path.join(os.path.expanduser('~'), 'scoop'), os.environ.get('SCOOP_GLOBAL'),
                  os.path.join(os.environ.get('ProgramData') or r'C:\ProgramData', 'scoop')):
        if scoop:
            roots.append(os.path.join(scoop, 'apps', 'git', 'current'))
    return roots


def git_bash():
    """The bash.exe of Git for Windows, or None when there is none."""
    if os.environ.get('VMEP_BASH'):
        return os.environ['VMEP_BASH'] if os.path.isfile(os.environ['VMEP_BASH']) else None
    if os.name != 'nt':
        return shutil.which('bash') or shutil.which('sh')
    return next((os.path.join(r, 'bin', 'bash.exe') for r in candidates() if os.path.isfile(os.path.join(r, 'bin', 'bash.exe'))),
                None)
