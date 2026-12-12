"""Check a finished video before it is posted: frame size, frame rate, length, an audio track, loudness and true peak.

    python check_video.py video.mp4 [--size 1920x1080] [--duration 60] [--lufs -14]
    python check_video.py video.mp4 --sfx mixed             (also measure each sound cue finish_video.py mixed in)
    python check_video.py video.mp4 --sfx 7.75,55.1         (or these cues, as measure_sfx.py)

Prints "✓ Ready" or one "!" line per problem and exits 1. Loudness passes within 1 LU of the target, true peak at or
below -1.0 dBTP, length within 0.1 s, frame count matching the length. Sound cues: finish_video.py writes the cues it
really mixed in (a sound missing from the library is left out) to <video>.work/timing.json; only those are measured,
a cue given here that is not in that list is named and skipped, so a left-out sound never asks for a louder volume.
"""
import argparse, json, os, re, subprocess, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from measure_sfx import rise_at   # noqa: E402


def probe(path):
    r = subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'stream=codec_type,width,height,r_frame_rate,nb_frames:format=duration',
                        '-of', 'default=nw=1', path], capture_output=True, text=True, encoding='utf-8', errors='replace')
    info = {'audio': False}
    for line in r.stdout.splitlines():
        k, _, v = line.partition('=')
        if k == 'codec_type' and v == 'audio':
            info['audio'] = True
        elif k in ('width', 'height') and v.isdigit():
            info[k] = int(v)
        elif k == 'r_frame_rate' and 'fps' not in info and v != '0/0':
            n, d = v.split('/')
            info['fps'] = float(n) / float(d)
        elif k == 'nb_frames' and v.isdigit() and 'frames' not in info:
            info['frames'] = int(v)
        elif k == 'duration':
            info['duration'] = float(v)
    return info


def loudness(path):
    r = subprocess.run(['ffmpeg', '-hide_banner', '-nostats', '-i', path, '-af', 'ebur128=peak=true', '-f', 'null', '-'],
                       capture_output=True, text=True, encoding='utf-8', errors='replace')
    tail = r.stderr[r.stderr.rfind('Summary:'):]
    i = re.search(r'I:\s+(-?[\d.]+) LUFS', tail)
    p = re.search(r'Peak:\s+(-?[\d.]+|-inf) dBFS', tail)
    return (float(i.group(1)) if i else None), (float(p.group(1)) if p and p.group(1) != '-inf' else None)


def mixed_cues(video):
    """The times of the sound cues finish_video.py mixed into `video` (its <video>.work/timing.json), or None when that
    record is missing or was written before finish_video.py kept the list (a video finished some other way)."""
    path = os.path.splitext(video)[0] + '.work'
    try:
        with open(os.path.join(path, 'timing.json'), encoding='utf-8') as f:
            cues = json.load(f).get('sfx')
    except (OSError, ValueError, AttributeError):
        return None
    return [float(t) for t in cues] if isinstance(cues, list) else None


def cues_to_measure(given, mixed):
    """(times to measure, times skipped because they are not in the mix). given: 'mixed', '7.75,55.1' or None."""
    if not given:
        return [], []
    if given.strip().lower() == 'mixed':
        return list(mixed or []), []
    times = [float(x) for x in given.split(',') if x.strip()]
    if mixed is None:
        return times, []
    inside = lambda t: any(abs(t - m) < 0.01 for m in mixed)
    return [t for t in times if inside(t)], [t for t in times if not inside(t)]


def problems(info, lufs, peak, size=None, dur=None, target=-14.0):
    out = []
    if size and (info.get('width'), info.get('height')) != size:
        out.append(f'size {info.get("width")}x{info.get("height")}, expected {size[0]}x{size[1]}')
    if dur and abs(info.get('duration', 0) - dur) > 0.1:
        out.append(f'length {info.get("duration", 0):.2f} s, expected {dur:g} s')
    if info.get('frames') and info.get('fps') and abs(info['frames'] - info['duration'] * info['fps']) > 2:
        out.append(f'{info["frames"]} frames for {info["duration"]:.2f} s at {info["fps"]:g} fps: frames missing or doubled')
    if not info['audio']:
        out.append('no audio track')
    elif lufs is None or abs(lufs - target) > 1.0:
        out.append(f'loudness {lufs} LUFS, target {target:g}')
    if info['audio'] and peak is not None and peak > -1.0:
        out.append(f'true peak {peak:.1f} dBTP: may clip after upload (keep at or below -1.0)')
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('video')
    ap.add_argument('--size')
    ap.add_argument('--duration', type=float)
    ap.add_argument('--lufs', type=float, default=-14.0)
    ap.add_argument('--sfx')
    a = ap.parse_args()
    info = probe(a.video)
    lufs, peak = loudness(a.video) if info['audio'] else (None, None)
    size = tuple(int(x) for x in a.size.lower().split('x')) if a.size else None
    issues = problems(info, lufs, peak, size, a.duration, a.lufs)
    print(f'  {info.get("width")}x{info.get("height")} {info.get("fps", 0):g} fps · {info.get("duration", 0):.1f} s · '
          f'{lufs} LUFS, peak {peak} dBTP')
    mixed = mixed_cues(a.video)
    if a.sfx and a.sfx.strip().lower() == 'mixed' and mixed is None:
        issues.append(f'no record of the sound cues mixed in ({os.path.splitext(a.video)[0]}.work/timing.json): run '
                      'finish_video.py again, or give the times with --sfx 7.75,55.1')
    try:
        measure, skipped = cues_to_measure(a.sfx, mixed)
    except ValueError:
        sys.exit(f'--sfx takes "mixed" or times in seconds separated by commas, not {a.sfx!r}')
    for t in skipped:
        print(f'  sound at {t:g}s: not in the mix (finish_video left it out), not measured')
    if a.sfx and not measure and mixed is not None:
        print('  no sound effects in the mix: nothing to measure')
    for t in measure:
        before, at, ok = rise_at(a.video, t)
        print(f'  sound at {t:g}s: {before:.1f} dB -> {at:.1f} dB' + ('' if ok else '  (not heard: raise its volume)'))
        if not ok:
            issues.append(f'sound cue at {t:g}s does not rise above what is before it')
    for x in issues:
        print(f'! {x}')
    print('✓ Ready' if not issues else f'{len(issues)} problem(s)')
    sys.exit(1 if issues else 0)


if __name__ == '__main__':
    for _s in (sys.stdout, sys.stderr):   # ✓, ✗, Vietnamese and paths on any console code page, piped or not
        getattr(_s, 'reconfigure', lambda **k: None)(encoding='utf-8', errors='replace')
    main()
