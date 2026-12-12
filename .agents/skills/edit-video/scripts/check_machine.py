"""Check this machine has what the video skills need, and install only what the user agreed to.

    python check_machine.py                          # the editor: Python packages, ffmpeg, a browser; the VieNeu voice
    python check_machine.py --blender                # also Blender and Git Bash for the render scripts
    python check_machine.py --install ITEM[,ITEM]    # install the items named (the key at the end of each ✗ line)
    python check_machine.py --install all            # every missing item

Nothing is installed without --install, and every command is printed before it runs. Python packages go, at pinned
versions (their own dependencies pinned too), into the skills' own environment ~/.video-mep/venv, never into the Python
running this, which only counts once that environment exists. The VieNeu voice is never installed or downloaded here:
the user installs it from its GitHub page (VIENEU_GITHUB) and runs it once there, which fetches its voice model; this
script only says whether it is there, and without it the voice steps wait while render, music, sound effects and
loudness still work. ffmpeg, Blender and Git come
from winget (Windows) or brew (macOS); no licence or source agreement is accepted on the user's behalf: winget asks
the user, and when it cannot ask here the line to run in their own terminal is printed. On Windows the render scripts
(.sh) need Git for Windows' bash: the `bash` of WSL does not count, it sees neither Windows' Python nor its paths.
The sound library kho-am-thanh is optional: films are made without sound effects when it is missing. Exits 1 while
anything required is still missing; before the last line it names the Python that runs the skills' scripts.
"""
import argparse, glob, importlib.util, json, os, platform, shutil, subprocess, sys, tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from git_bash import git_bash   # noqa: E402  (one copy, shared with the project's run_sh.py)

HOME = os.path.expanduser('~')
WIN, MAC = platform.system() == 'Windows', platform.system() == 'Darwin'
BIN = ('Scripts', 'python.exe') if WIN else ('bin', 'python')
VENV_DIR = os.path.join(HOME, '.video-mep', 'venv')
VIENEU_DIR = os.path.join(HOME, '.video-mep', 'vieneu')
VIENEU_VERSION = '3.8.3'
# tested versions; the markers keep Python 3.10 on the last releases that still support it
PACKAGES = {'playwright': ['playwright==1.64.1'],
            'numpy': ['numpy==2.4.4; python_version >= "3.11"', 'numpy==2.2.6; python_version < "3.11"'],
            'soundfile': ['soundfile==0.13.1'],
            'scipy': ['scipy==1.17.1; python_version >= "3.11"', 'scipy==1.15.3; python_version < "3.11"']}
# what those packages pull in, at the versions resolved for Python 3.10, 3.12 and 3.14 (09/12/2026)
DEPENDENCY_PINS = ['greenlet==3.5.6', 'pyee==14.0.0; python_version >= "3.12"', 'pyee==13.0.1; python_version < "3.12"',
                   'typing-extensions==4.16.0', 'cffi==2.1.1', 'pycparser==3.12; python_version >= "3.11"',
                   'pycparser==3.11; python_version < "3.11"']
# every package of the VieNeu environment the voice was tested with (Python 3.12)
VIENEU_LOCK = '''
annotated-doc==0.0.6 annotated-types==0.8.0 anyio==4.16.0 brotli==1.2.1 certifi==2026.10.23 cffi==2.1.1
charset-normalizer==3.5.2 click==8.5.1 cloudpickle==3.1.2 colorama==0.4.6 decorator==5.3.1 fastapi==0.162.5
filelock==4.2.10 flatbuffers==25.12.19 fsspec==2026.9.0 gradio==6.31.0 gradio-client==2.7.2 groovy==0.1.2
h11==0.16.0 hf-gradio==0.4.1 hf-xet==1.8.0 httpcore==1.0.9 httpcore2==2.16.0 httpx==0.28.1 httpx2==2.16.0
huggingface-hub==2.4.0 idna==3.20 jinja2==3.1.6 joblib==1.6.0 kaldi-native-fbank==1.23.1 lazy-loader==0.6
librosa==1.0.0 llvmlite==0.50.0 markdown-it-py==4.3.0 markupsafe==3.0.4 mdurl==0.1.2 msgpack==1.2.4 narwhals==2.28.0
numba==0.68.1 numpy==2.5.4 onnxruntime==1.31.1 opentelemetry-api==1.45.2 orjson==3.13.0 packaging==26.3
pandas==3.1.1 pillow==12.3.0 platformdirs==4.14.5 pooch==1.9.0 protobuf==7.36.2 pycparser==3.12 pydantic==2.14.3
pydantic-core==2.50.4 pydub==0.25.1 pygments==2.21.0 python-dateutil==4.0.0 python-multipart==0.0.33 pytz==2026.6
pyyaml==6.0.3 requests==2.34.2 rich==15.0.0 safehttpx==0.1.7 scikit-learn==1.9.1 scipy==1.18.1 sea-g2p==0.10.0
semantic-version==2.10.0 shellingham==1.5.4 soundfile==0.14.0 soxr==1.1.0 starlette==1.10.0 threadpoolctl==3.8.0
tokenizers==0.23.3 tomlkit==0.14.0 tqdm==4.70.1 truststore==0.10.5 typer==0.29.1 typing-extensions==4.16.0
typing-inspection==0.4.5 tzdata==2026.6 urllib3==2.8.0 uvicorn==0.54.0 vieneu==3.8.3
'''.split()
# the voice model files VieNeu reads on a CPU, at the revisions tested with vieneu 3.8.3 (Hugging Face commit ids)
VIENEU_MODELS = [
    ('pnnbao-ump/VieNeu-TTS-v3-Turbo', '61b85e3d937fbbacb387714180e8182823512523',
     ['config.json', 'denoiser.onnx', 'speaker_encoder.onnx', 'onnx_update/config.json', 'onnx_update/tokenizer.json',
      'onnx_update/vieneu_prefill.onnx', 'onnx_update/vieneu_decode_step.onnx', 'onnx_update/vieneu_acoustic_cached.onnx',
      'onnx_update/vieneu_backbone_shared.data', 'onnx_update/vieneu_v3_heads.npz']),
    ('OpenMOSS-Team/MOSS-Audio-Tokenizer-Nano-ONNX', 'ceff0d0749bfb3fa2d61149794ec6feef0d1e1ae',
     ['moss_audio_tokenizer_decode_full.onnx', 'moss_audio_tokenizer_decode_shared.data',
      'moss_audio_tokenizer_decode_step.onnx', 'codec_browser_onnx_meta.json', 'moss_audio_tokenizer_encode.onnx',
      'moss_audio_tokenizer_encode.data']),
]
SIZE = {'packages': 'about 150 MB', 'browser': 'about 150 MB', 'ffmpeg': 'about 100 MB', 'blender': 'about 400 MB',
        'git': 'Git for Windows, about 350 MB'}
# the VieNeu voice: the user installs it from its official page, these scripts never install or download it
VIENEU_GITHUB = 'https://github.com/pnnbao97/VieNeu-TTS'
VIENEU_HOW = (f'install it yourself as {VIENEU_GITHUB} shows (the teacher shows how in the course video) and run it '
              'once there so it fetches its voice model; if it is installed and not found here, set VMEP_VIENEU_PY to '
              'the python that has vieneu')


def run(cmd):
    print('  $ ' + ' '.join(cmd), flush=True)
    try:
        return subprocess.run(cmd).returncode == 0
    except OSError as e:
        print(f'  could not start {cmd[0]}: {e}')
        return False


def which(*names):
    return next((shutil.which(n) for n in names if shutil.which(n)), None)


def venv_python():
    p = os.path.join(VENV_DIR, *BIN)
    return p if os.path.exists(p) else None


def skills_python():
    """The Python that runs the skills' scripts: VMEP_PY, else the skills' environment (made by --install packages)."""
    return own_python() or os.path.join(VENV_DIR, *BIN)


def own_python():
    """The Python of the skills' own environment (or VMEP_PY), None until it is made."""
    p = os.environ.get('VMEP_PY')
    return p if p and os.path.exists(p) else venv_python()


def missing_packages(py=None):
    py = py or own_python()
    if not py:   # the packages count only inside the skills' environment, never in the Python running this
        return list(PACKAGES)
    if os.path.normcase(os.path.abspath(py)) == os.path.normcase(os.path.abspath(sys.executable)):
        return [m for m in PACKAGES if importlib.util.find_spec(m) is None]
    code = 'import importlib.util, json, sys; print(json.dumps([m for m in sys.argv[1:] if importlib.util.find_spec(m) is None]))'
    try:
        r = subprocess.run([py, '-c', code, *PACKAGES], capture_output=True, text=True, timeout=120)
        return json.loads(r.stdout) if r.returncode == 0 else list(PACKAGES)
    except (OSError, ValueError, subprocess.TimeoutExpired):
        return list(PACKAGES)


def requirements():
    return [r for reqs in PACKAGES.values() for r in reqs]


def has_vieneu(py):
    try:
        return subprocess.run([py, '-c', 'import importlib.util, sys; sys.exit(importlib.util.find_spec("vieneu") is None)'],
                              capture_output=True, timeout=120).returncode == 0
    except (OSError, subprocess.TimeoutExpired):
        return False


def vieneu_python():
    """The Python that has vieneu: VMEP_VIENEU_PY, ~/.video-mep/vieneu, the skills' environment, then this Python (where
    `pip install vieneu` of its GitHub page puts it). None while the voice is not installed."""
    for p in (os.environ.get('VMEP_VIENEU_PY'), os.path.join(VIENEU_DIR, *BIN), own_python(), sys.executable):
        if p and os.path.exists(p) and has_vieneu(p):
            return p
    return None


def hf_cache():
    """Hugging Face's cache folder, found the way huggingface_hub finds it."""
    if os.environ.get('HF_HUB_CACHE'):
        return os.path.expanduser(os.environ['HF_HUB_CACHE'])
    home = os.environ.get('HF_HOME') or os.path.join(os.environ.get('XDG_CACHE_HOME') or os.path.join(HOME, '.cache'), 'huggingface')
    return os.path.join(os.path.expanduser(home), 'hub')


def model_pinned(cache=None):
    """True when every voice model is in the cache at its pinned revision and that revision is the one read offline."""
    cache = cache or hf_cache()
    for repo, sha, _ in VIENEU_MODELS:
        folder = os.path.join(cache, 'models--' + repo.replace('/', '--'))
        try:
            with open(os.path.join(folder, 'refs', 'main'), encoding='utf-8') as f:
                if f.read().strip() != sha:
                    return False
        except OSError:
            return False
        if not os.path.isdir(os.path.join(folder, 'snapshots', sha)):
            return False
    return True


def model_cached(cache=None):
    """True when VieNeu's voice model is in the Hugging Face cache (any revision): voice.py reads it offline."""
    snaps = os.path.join(cache or hf_cache(), 'models--' + VIENEU_MODELS[0][0].replace('/', '--'), 'snapshots')
    return os.path.isdir(snaps) and bool(os.listdir(snaps))


def voice_status():
    """(ready, info) of the VieNeu voice. Optional here: without it the voice steps wait, the rest works."""
    py = vieneu_python()
    if not py:
        return False, 'not installed: ' + VIENEU_HOW
    if not model_cached():
        return False, f'{py}, but its voice model is not on this machine yet: run VieNeu once as {VIENEU_GITHUB} shows'
    return True, py


def browser():
    paths = [r'C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe', r'C:\Program Files\Microsoft\Edge\Application\msedge.exe',
             r'C:\Program Files\Google\Chrome\Application\chrome.exe', '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',
             '/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge']
    found = next((p for p in paths if os.path.exists(p)), None) or which('msedge', 'google-chrome', 'chromium', 'chrome')
    if found:
        return found
    pw = glob.glob(os.path.join(os.environ.get('LOCALAPPDATA', HOME), 'ms-playwright', 'chromium-*')) + glob.glob(os.path.join(HOME, '.cache', 'ms-playwright', 'chromium-*'))
    return pw[0] if pw else None


def blender():
    if os.environ.get('BLENDER') and os.path.exists(os.environ['BLENDER']):
        return os.environ['BLENDER']
    found = sorted(glob.glob(r'C:\Program Files\Blender Foundation\Blender *\blender.exe')) + glob.glob('/Applications/Blender.app/Contents/MacOS/Blender')
    return found[-1] if found else which('blender')


def sounds():
    here = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    for d in (os.environ.get('VMEP_SFX_DIR'), os.path.join(here, 'kho-am-thanh')):
        if d and (glob.glob(os.path.join(d, '*.mp3')) or glob.glob(os.path.join(d, '*.wav'))):
            return d
    return None


def checks(with_blender):
    """(name, ok, info, item key or None); item None means nothing to install (or optional)."""
    gone = missing_packages()
    where = ('missing ' + ', '.join(gone) + ('' if own_python() else f' (environment {VENV_DIR} not made yet)')) if gone else own_python()
    out = [('Python 3.10+', sys.version_info >= (3, 10), sys.version.split()[0], None),
           ('Python packages (' + ', '.join(PACKAGES) + ')', not gone, where, 'packages'),
           ('ffmpeg + ffprobe', bool(which('ffmpeg') and which('ffprobe')), which('ffmpeg') or '', 'ffmpeg'),
           ('Browser (Edge / Chrome / Playwright Chromium)', bool(browser()), browser() or '', 'browser')]
    if with_blender:
        out.append(('Blender', bool(blender()), blender() or '', 'blender'))
        out.append(('Git Bash (Git for Windows)' if WIN else 'POSIX shell (sh)', bool(git_bash()),
                    git_bash() or ('not found; the bash of WSL does not count' if WIN else ''), 'git' if WIN else None))
    return out


def agreement_tool(cmd, hint):
    """Run a package manager that may ask the user to accept terms; never accept them on the user's behalf."""
    if run(cmd):
        return True
    print(f'  {hint}: run this in your own terminal and answer its questions there:\n    {" ".join(cmd)}')
    return False


def ensure_venv():
    if venv_python():
        return True
    return run([sys.executable, '-m', 'venv', VENV_DIR]) and bool(venv_python())


def pins_file(lines):
    """A constraints file (pip -c / uv --constraint) holding `lines`; the caller removes it."""
    with tempfile.NamedTemporaryFile('w', suffix='.txt', delete=False, encoding='utf-8') as f:
        f.write('\n'.join(lines) + '\n')
    return f.name


def with_pins(lines, cmd):
    path = pins_file(lines)
    try:
        return run(cmd + [path])
    finally:
        os.unlink(path)


def install(item):
    if item == 'packages':
        return ensure_venv() and with_pins(DEPENDENCY_PINS, [venv_python(), '-m', 'pip', 'install', *requirements(), '-c'])
    if item == 'browser':
        py = skills_python()
        if 'playwright' in missing_packages(py):
            print('  install the Python packages first (--install packages)')
            return False
        return run([py, '-m', 'playwright', 'install', 'chromium'])
    if item == 'ffmpeg':
        if WIN:
            return agreement_tool(['winget', 'install', '--id', 'Gyan.FFmpeg', '-e'], 'ffmpeg')
        return run(['brew', 'install', 'ffmpeg']) if MAC else (print('  install ffmpeg with your package manager (apt install ffmpeg)') or False)
    if item == 'git':
        return agreement_tool(['winget', 'install', '--id', 'Git.Git', '-e'], 'Git for Windows') if WIN else False
    if item == 'blender':
        if WIN:
            return agreement_tool(['winget', 'install', '--id', 'BlenderFoundation.Blender', '-e'], 'Blender')
        return run(['brew', 'install', '--cask', 'blender']) if MAC else (print('  install Blender from blender.org') or False)
    return False


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--blender', action='store_true')
    ap.add_argument('--install', nargs='?', const='all', default=None, metavar='ITEM[,ITEM]',
                    help='install these items (keys shown on the ✗ lines), or all missing ones')
    a = ap.parse_args()
    missing = []
    for name, ok, info, item in checks(a.blender):
        hint = f'  [--install {item}, {SIZE[item]}]' if not ok and item in SIZE else ''
        print(f'{"✓" if ok else "✗"} {name}' + (f'  ({info})' if info else '') + hint)
        if not ok:
            missing.append((name, item))
    found = sounds()
    print(f'{"✓" if found else "○"} Sound library kho-am-thanh (optional)  ({found or "none: films are made without sound effects"})')
    voice_ok, voice_info = voice_status()
    print(f'{"✓" if voice_ok else "✗"} VieNeu voice (optional: without it the voice steps wait; render, music, sound '
          f'effects and loudness still work)  ({voice_info})')
    wanted = [k.strip() for k in (a.install or '').split(',') if k.strip()]
    if 'vieneu' in wanted:   # never installed here: the user installs it from its GitHub page
        print(f'  --install vieneu: the voice is not installed by these scripts; {VIENEU_HOW}')
        wanted.remove('vieneu')
    if missing and wanted:
        unknown = [k for k in wanted if k != 'all' and k not in SIZE]
        if unknown:
            sys.exit(f'unknown item(s) {", ".join(unknown)}: use {", ".join(SIZE)} or all')
        print()
        order = list(SIZE)   # packages before the browser
        for item in sorted({i for _, i in missing if i and ('all' in wanted or i in wanted)}, key=order.index):
            print(f'Installing {item} …', flush=True)
            if not install(item):
                print(f'  {item} did not install; see the lines above')
        print('\nAfter installing:')
        missing = [(n, i) for n, ok, _, i in checks(a.blender) if not ok]
        for n, _ in missing:
            print(f'✗ {n}')
    if a.blender and blender() and not os.environ.get('BLENDER'):
        b = blender()   # the render scripts default to Blender 5.3 under Program Files
        print(f'Blender scripts: export BLENDER="{b}" (Git Bash)' + (f" or $env:BLENDER = '{b}' (PowerShell)" if WIN else '') +
              ' (they default to Blender 5.3 under Program Files)')
    print(f'Python for the skills: {skills_python()}' + ('' if own_python() else ' (made by --install packages)'))
    if missing:
        print(f'{len(missing)} item(s) missing' + ('' if a.install else ': ask the user, then run again with --install <item>') +
              ('; open a new terminal if something just installed is not seen yet' if a.install else ''))
        sys.exit(1)
    print('✓ Machine ready' + ('' if voice_ok else ' (no VieNeu voice yet: films without voice until it is installed)'))


if __name__ == '__main__':
    for _s in (sys.stdout, sys.stderr):   # ✓, ✗, Vietnamese and paths on any console code page, piped or not
        getattr(_s, 'reconfigure', lambda **k: None)(encoding='utf-8', errors='replace')
    main()
