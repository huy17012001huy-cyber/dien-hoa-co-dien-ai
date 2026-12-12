"""Prove each sound cue is heard: mean level for 0.4 s at the cue against the 0.4 s that ends 0.1 s before it.
A cue that rises less than 1 dB is masked by the voice or the music.

    python measure_sfx.py video.mp4 7.75 17.1 55.1
"""
import re, subprocess, sys

MIN_RISE_DB = 1.0


def mean_db(path, start, length=0.4):
    r = subprocess.run(['ffmpeg', '-hide_banner', '-ss', f'{max(0.0, start):.3f}', '-t', f'{length}', '-i', path, '-af', 'volumedetect', '-f', 'null', '-'],
                       capture_output=True, text=True, encoding='utf-8', errors='replace')
    m = re.search(r'mean_volume:\s+(-?[\d.]+|-inf) dB', r.stderr)
    return float(m.group(1)) if m and m.group(1) != '-inf' else -91.0


def rise_at(path, t):
    before, at = mean_db(path, t - 0.5), mean_db(path, t)
    return before, at, at - before >= MIN_RISE_DB


def main():
    if len(sys.argv) < 3:
        sys.exit(__doc__)
    bad = 0
    for t in (float(x) for x in sys.argv[2:]):
        before, at, ok = rise_at(sys.argv[1], t)
        bad += not ok
        print(f'{t:g}: {before:.1f} dB -> {at:.1f} dB' + ('' if ok else '  (not heard)'))
    sys.exit(1 if bad else 0)


if __name__ == '__main__':
    for _s in (sys.stdout, sys.stderr):   # ✓, ✗, Vietnamese and paths on any console code page, piped or not
        getattr(_s, 'reconfigure', lambda **k: None)(encoding='utf-8', errors='replace')
    main()
