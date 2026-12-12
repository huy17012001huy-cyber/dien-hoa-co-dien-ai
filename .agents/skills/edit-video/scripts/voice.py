"""Vietnamese voice lines, offline, with VieNeu-TTS v3 Turbo (48 kHz). Lines are cached by voice + text, and all
missing lines of a call are made with one model load (the first load takes 1-2 minutes, then about 1 s a line).

    python voice.py --list
    python voice.py --voice "Hải Đăng" --text "Ống đúng màu, đúng hệ." --out line.wav

From another script: prepare_voices(cache, voice, texts) once, then voice_file(cache, voice, text) per line.

The user installs VieNeu from its GitHub page (https://github.com/pnnbao97/VieNeu-TTS) and runs it once there, which fetches the voice
model; this script reads that model offline and never downloads anything: when VieNeu or its model is missing it
stops, says so and points at that page. The Python with vieneu is found as check_machine.py finds it
(VMEP_VIENEU_PY, ~/.video-mep/vieneu, the skills' environment, this Python).
"""
import argparse, hashlib, json, os, subprocess, sys, tempfile

DEFAULT_VOICE = 'Hải Đăng'
WORKER = r'''
import json, sys, vieneu
jobs = json.load(open(sys.argv[1], encoding="utf-8"))
tts = vieneu.Vieneu()
if jobs == "list":
    print(json.dumps([v[0] if isinstance(v, (list, tuple)) else v for v in tts.list_preset_voices()], ensure_ascii=False))
    sys.exit()
for j in jobs:
    tts.save(tts.infer(j["text"], voice=j["voice"]), j["out"])
    print("made", j["out"], flush=True)
'''


def vieneu_python():
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import check_machine
    py = check_machine.vieneu_python()
    if py:
        return py
    sys.exit('The VieNeu voice is not installed (nothing was downloaded): ' + check_machine.VIENEU_HOW +
             '. Meanwhile the film can be made without voice (leave "voice" out of the spec).')


def cache_path(cache, voice, text):
    return os.path.join(cache, hashlib.sha1(f'{voice}|{text}'.encode('utf-8')).hexdigest()[:12] + '.wav')


def run_worker(jobs):
    with tempfile.NamedTemporaryFile('w', suffix='.json', delete=False, encoding='utf-8') as f:
        json.dump(jobs, f, ensure_ascii=False)
    # always offline: the voice model is fetched only by VieNeu itself, run by the user as its GitHub page shows
    env = {**os.environ, 'PYTHONIOENCODING': 'utf-8', 'HF_HUB_OFFLINE': '1'}
    try:
        r = subprocess.run([vieneu_python(), '-X', 'utf8', '-c', WORKER, f.name], capture_output=True, text=True,
                           encoding='utf-8', errors='replace', env=env)
    finally:
        os.unlink(f.name)
    if r.returncode and 'offline' in (r.stderr or '').lower():
        sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
        from check_machine import VIENEU_GITHUB
        sys.exit(f'VieNeu has no voice model on this machine. Nothing was downloaded. Run VieNeu once as {VIENEU_GITHUB} '
                 'shows (it fetches its model), then make the voice again; meanwhile the film can go without voice.')
    if r.returncode:
        sys.exit(f'VieNeu failed:\n{r.stderr[-2000:]}')
    return r.stdout


def prepare_voices(cache, voice, texts):
    """Make every line not yet in `cache`, in one model load."""
    os.makedirs(cache, exist_ok=True)
    jobs, seen = [], set()
    for t in texts:
        out = cache_path(cache, voice, t)
        if out not in seen and not os.path.exists(out):
            jobs.append({'text': t, 'voice': voice, 'out': out})
        seen.add(out)
    if jobs:
        print(f'VieNeu: {len(jobs)} line(s), voice {voice}', flush=True)
        run_worker(jobs)


def voice_file(cache, voice, text):
    out = cache_path(cache, voice, text)
    if not os.path.exists(out):
        prepare_voices(cache, voice, [text])
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--list', action='store_true')
    ap.add_argument('--voice', default=DEFAULT_VOICE)
    ap.add_argument('--text')
    ap.add_argument('--out')
    a = ap.parse_args()
    if a.list:
        print('\n'.join(json.loads(run_worker('list'))))
        return
    if not (a.text and a.out):
        sys.exit('give --text and --out, or --list')
    run_worker([{'text': a.text, 'voice': a.voice, 'out': os.path.abspath(a.out)}])
    print(f'✓ {a.out}')


if __name__ == '__main__':
    for _s in (sys.stdout, sys.stderr):   # ✓, ✗, Vietnamese and paths on any console code page, piped or not
        getattr(_s, 'reconfigure', lambda **k: None)(encoding='utf-8', errors='replace')
    main()
