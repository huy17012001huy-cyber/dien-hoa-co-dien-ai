"""Finish one silent render into a delivered video, with no account and no paid tool: voice lines (VieNeu, offline,
cached), burned captions (ASS at the frame's own size), sound effects from the kho-am-thanh library, a bed ducked
under the voice, then loudness to -14 LUFS (true peak -1.5 dBTP) with the picture copied, not re-encoded.

    python finish_video.py <spec.json>

spec (paths relative to the spec's folder):
{ "video": "...mp4", "size": [w, h], "duration": 15, "out": "...mp4",
  "voice": {"name": "Hải Đăng", "lines": [{"t": 0.4, "text": "...", "caption": "..."}]},
  "captions": {"font_size": 46, "margin_v": 150},            # omit for no captions
  "sfx": [{"file": "chuyen-canh_whoosh-nhanh.mp3", "t": 3.0, "vol": 0.45}],
  "bed": {"file": "...wav", "vol": 0.22} }

A sound cue whose file is not in the library is left out (⚠). The cues really mixed are printed and written with the
voice timing to <out>.work/timing.json ("sfx"), where `check_video.py <out> --sfx mixed` reads them: only those are
measured, so a cue left out never fails the check.
"""
import json, os, re, subprocess, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from voice import prepare_voices, voice_file   # noqa: E402  (re-exported for voice_layout.py)

# the sound library is the kho-am-thanh skill installed beside this one (same folder of skills, whichever AI)
SFX_DIR = os.environ.get('VMEP_SFX_DIR') or os.path.join(
    os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), 'kho-am-thanh')
LUFS, TRUE_PEAK = -14.0, -1.5


def run(cmd, **kw):
    r = subprocess.run(cmd, capture_output=True, text=True, encoding='utf-8', errors='replace', shell=isinstance(cmd, str), **kw)
    if r.returncode:
        sys.exit(f'failed: {cmd}\n{r.stdout[-1500:]}\n{r.stderr[-1500:]}')
    return r.stdout + r.stderr


def available_sfx(cues, folder=None):
    """[(cue, file)] of the sound cues whose file is in the library; a missing one is left out with a notice (the
    library may not be installed: films are made without sound effects then)."""
    folder = folder or SFX_DIR
    found = []
    for s in cues or []:
        f = os.path.join(folder, s['file'])
        if os.path.isfile(f):
            found.append((s, f))
        else:
            print(f'⚠ sound effect {s["file"]} is not in {folder}: left out, the film is made without it', flush=True)
    return found


def duration(path):
    return float(run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', path]).strip())


def lead_silence(path):
    """Seconds of silence at the head of a sound file (kho-am-thanh files often start 0.1-0.4 s late)."""
    r = subprocess.run(['ffmpeg', '-hide_banner', '-i', path, '-af', 'silencedetect=n=-45dB:d=0.03', '-f', 'null', '-'],
                       capture_output=True, text=True, encoding='utf-8', errors='replace')
    starts = [float(l.split('silence_start:')[1]) for l in r.stderr.splitlines() if 'silence_start:' in l]
    ends = [float(l.split('silence_end:')[1].split('|')[0]) for l in r.stderr.splitlines() if 'silence_end:' in l]
    return ends[0] if starts and ends and starts[0] <= 0.01 else 0.0


def ass_time(s):
    h, m = int(s // 3600), int(s % 3600 // 60)
    return f'{h}:{m:02d}:{s % 60:05.2f}'


def write_ass(path, size, cues, font_size, margin_v):
    w, h = size
    head = f"""[Script Info]
ScriptType: v4.00+
PlayResX: {w}
PlayResY: {h}
WrapStyle: 0

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Cap,Arial,{font_size},&H00FFFFFF,&H00FFFFFF,&H00383226,&H00383226,0,0,0,0,100,100,0,0,3,14,0,2,{int(w * 0.1)},{int(w * 0.1)},{margin_v},1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    body = ''.join(f'Dialogue: 0,{ass_time(a)},{ass_time(b)},Cap,,0,0,0,,{t}\n' for a, b, t in cues)
    open(path, 'w', encoding='utf-8-sig').write(head + body)


def loudnorm_stats(text):
    """The JSON block loudnorm prints after its first pass."""
    m = re.search(r'\{[^{}]*"input_i"[^{}]*\}', text)
    if not m:
        sys.exit('loudnorm printed no measurement')
    return json.loads(m.group(0))


def true_peak(path):
    r = subprocess.run(['ffmpeg', '-hide_banner', '-nostats', '-i', path, '-af', 'ebur128=peak=true', '-f', 'null', '-'],
                       capture_output=True, text=True, encoding='utf-8', errors='replace')
    m = re.search(r'Peak:\s+(-?[\d.]+) dBFS', r.stderr[r.stderr.rfind('Summary:'):])
    return float(m.group(1)) if m else 0.0


def deliver(video, mix, out):
    """Two-pass loudnorm to -14 LUFS on the mix, mux with the picture copied, then measure: AAC can lift peaks above
    the limit it was given, so a delivered peak over -1 dBTP is redone with a tighter limit."""
    first = loudnorm_stats(run(['ffmpeg', '-hide_banner', '-i', mix, '-af', f'loudnorm=I={LUFS}:TP={TRUE_PEAK}:LRA=11:print_format=json', '-f', 'null', '-']))
    for tp in (TRUE_PEAK, TRUE_PEAK - 1.0, TRUE_PEAK - 2.0):
        ln = (f'loudnorm=I={LUFS}:TP={tp}:LRA=11:measured_I={first["input_i"]}:measured_TP={first["input_tp"]}:'
              f'measured_LRA={first["input_lra"]}:measured_thresh={first["input_thresh"]}:offset={first["target_offset"]}:linear=true')
        run(['ffmpeg', '-v', 'error', '-y', '-i', video, '-i', mix, '-map', '0:v:0', '-map', '1:a:0', '-c:v', 'copy',
             '-af', f'{ln},aresample=48000', '-c:a', 'aac', '-b:a', '192k', '-shortest', '-movflags', '+faststart', out])
        if true_peak(out) <= -1.0:
            return


def main(spec_path):
    root = os.path.dirname(os.path.abspath(spec_path))
    spec = json.load(open(spec_path, encoding='utf-8'))
    p = lambda x: os.path.join(root, x)
    work = p(os.path.splitext(spec['out'])[0] + '.work')
    os.makedirs(work, exist_ok=True)
    cache = p('voice/cache')
    dur = spec['duration']

    lines = []
    if spec.get('voice'):
        name = spec['voice']['name']
        prepare_voices(cache, name, [ln['text'] for ln in spec['voice']['lines']])
        for ln in spec['voice']['lines']:
            f = voice_file(cache, name, ln['text'])
            lines.append((ln['t'], f, duration(f), ln.get('caption', ln['text'])))
        for (t0, _, d0, _), (t1, *_) in zip(lines, lines[1:]):
            if t0 + d0 > t1:
                sys.exit(f'voice line at {t0}s ({d0:.2f}s) runs into the next line at {t1}s')
        if lines[-1][0] + lines[-1][2] > dur:
            sys.exit(f'last voice line ends after the video ({lines[-1][0] + lines[-1][2]:.2f}s > {dur}s)')

    # picture: burn captions (one cue per voice line) or keep the render as it is
    video = p(spec['video'])
    if spec.get('captions') and lines:
        cues = [(t, min(t + d + 0.25, dur), c) for t, _, d, c in lines]
        write_ass(os.path.join(work, 'captions.ass'), spec['size'], cues, spec['captions']['font_size'], spec['captions']['margin_v'])
        burned = os.path.join(work, 'picture.mp4')
        run(f'ffmpeg -v error -y -i "{video}" -vf "subtitles=captions.ass" -c:v libx264 -preset slow -crf 15 -pix_fmt yuv420p -an "{burned}"', cwd=work)
        video = burned

    # sound: voice + sfx + ducked bed
    inputs, chains, mixes = [], [], []
    def add(path):
        inputs.extend(['-i', path]); return len(inputs) // 2 - 1
    for k, (t, f, _, _) in enumerate(lines):
        i = add(f); chains.append(f'[{i}]aresample=48000,aformat=channel_layouts=stereo,adelay={int(t * 1000)}:all=1,asetpts=N/SR/TB[v{k}]'); mixes.append(f'[v{k}]')
    if lines:
        chains.append(f'{"".join(mixes)}amix=inputs={len(mixes)}:normalize=0,apad=whole_dur={dur},atrim=0:{dur},asplit=2[voice][key]')
    sfx = available_sfx(spec.get('sfx'))
    for k, (s, f) in enumerate(sfx):
        i = add(f)
        chains.append(f'[{i}]aresample=48000,aformat=channel_layouts=stereo,atrim=start={lead_silence(f):.3f},asetpts=PTS-STARTPTS,'
                      f'volume={s["vol"]},adelay={int(s["t"] * 1000)}:all=1,asetpts=N/SR/TB,apad=whole_dur={dur},atrim=0:{dur}[s{k}]')
    parts = (['[voice]'] if lines else []) + [f'[s{k}]' for k in range(len(sfx))]
    if spec.get('bed'):
        i = add(p(spec['bed']['file']))
        chains.append(f'[{i}]aresample=48000,aformat=channel_layouts=stereo,apad=whole_dur={dur},atrim=0:{dur},volume={spec["bed"]["vol"]},'
                      f'afade=t=in:d=0.6,afade=t=out:st={max(0, dur - 1.5)}:d=1.5[bedraw]')
        chains.append('[bedraw][key]sidechaincompress=threshold=0.03:ratio=6:attack=20:release=350[bed]' if lines else '[bedraw]anull[bed]')
        parts.append('[bed]')
    if not parts:
        sys.exit('nothing to hear: give voice, sfx or bed')
    chains.append(f'{"".join(parts)}amix=inputs={len(parts)}:normalize=0,atrim=0:{dur},alimiter=limit=0.7:level=0[mix]')
    mix = os.path.join(work, 'mix.wav')
    run(['ffmpeg', '-v', 'error', '-y', *inputs, '-filter_complex', ';'.join(chains), '-map', '[mix]', '-ar', '48000', mix])

    out = p(spec['out'])
    deliver(video, mix, out)
    json.dump({'voice': [{'t': t, 'end': round(t + d, 2), 'text': c} for t, _, d, c in lines],
               'sfx': [s['t'] for s, _ in sfx]},
              open(os.path.join(work, 'timing.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print('sound effects mixed at ' + ','.join(f'{s["t"]:g}' for s, _ in sfx) + ' s' if sfx else
          'no sound effects mixed: nothing for check_video.py --sfx to measure', flush=True)
    print(f'✓ {out} · {dur:g} s · {LUFS:g} LUFS target · picture copied')


if __name__ == '__main__':
    for _s in (sys.stdout, sys.stderr):   # ✓, ✗, Vietnamese and paths on any console code page, piped or not
        getattr(_s, 'reconfigure', lambda **k: None)(encoding='utf-8', errors='replace')
    main(sys.argv[1])
