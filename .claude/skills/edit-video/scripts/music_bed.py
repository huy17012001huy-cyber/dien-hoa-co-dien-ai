"""A free background bed made on this machine: soft pads on a chord loop, a bass pulse, a quiet pluck arpeggio and,
for "drive", a light kick and hat. No samples, no network, so there is no licence question.

    python music_bed.py --duration 60 --out audio/bed.wav [--tempo 92] [--chords Fmaj7,G,C,Am7] [--style calm|drive] [--seed 1]

Chords: a root (C, C#, Db ... B) and a quality: '' (major), m, 7, maj7, m7, sus4. One chord a bar of 4 beats.
The bed is mixed at about -18 LUFS; finish_video sets its final level under the voice.
"""
import argparse, sys
import numpy as np

SR = 48000
NOTE = {'C': 0, 'C#': 1, 'Db': 1, 'D': 2, 'D#': 3, 'Eb': 3, 'E': 4, 'F': 5, 'F#': 6, 'Gb': 6, 'G': 7, 'G#': 8, 'Ab': 8,
        'A': 9, 'A#': 10, 'Bb': 10, 'B': 11}
QUALITY = {'': (0, 4, 7), 'm': (0, 3, 7), '7': (0, 4, 7, 10), 'maj7': (0, 4, 7, 11), 'm7': (0, 3, 7, 10), 'sus4': (0, 5, 7)}


def parse_chord(name):
    root = name[:2] if name[1:2] in ('#', 'b') else name[:1]
    q = name[len(root):]
    if root not in NOTE or q not in QUALITY:
        raise ValueError(f'chord {name!r}: use a root C..B (# or b) and one of {sorted(QUALITY)}')
    return NOTE[root], QUALITY[q]


def hz(midi):
    return 440.0 * 2 ** ((midi - 69) / 12)


def lowpass(x, cutoff):
    a = np.exp(-2 * np.pi * cutoff / SR)
    try:
        from scipy.signal import lfilter
        return lfilter([1 - a], [1, -a], x)
    except ImportError:   # plain numpy: slower, same result
        pass
    y = np.empty_like(x)
    acc = 0.0
    for i in range(0, len(x), 4096):   # block-wise one-pole filter keeps numpy fast enough
        seg = x[i:i + 4096]
        out = np.empty_like(seg)
        for k, v in enumerate(seg):
            acc = (1 - a) * v + a * acc
            out[k] = acc
        y[i:i + 4096] = out
    return y


def env(n, attack, release):
    e = np.ones(n)
    a, r = min(n, int(attack * SR)), min(n, int(release * SR))
    e[:a] = np.linspace(0, 1, a)
    if r:
        e[-r:] *= np.linspace(1, 0, r)
    return e


def saw(f, n, rng):
    t = np.arange(n) / SR
    ph = rng.random()
    return sum(np.sin(2 * np.pi * (f * k * t + ph)) / k for k in range(1, 9))


def make(duration, tempo, chords, style, seed):
    rng = np.random.default_rng(seed)
    n = int(duration * SR)
    beat = 60 / tempo
    bar = int(4 * beat * SR)
    left, right = np.zeros(n), np.zeros(n)
    prog = [parse_chord(c) for c in chords]
    for b, start in enumerate(range(0, n, bar)):
        root, ivs = prog[b % len(prog)]
        m = min(bar + int(0.4 * SR), n - start)          # pads ring a little into the next bar
        for k, iv in enumerate(ivs):
            f = hz(48 + 12 + root + iv)
            pad = (saw(f * 0.997, m, rng) + saw(f * 1.003, m, rng)) * env(m, 0.6, 0.8) * 0.05
            pan = 0.35 + 0.3 * (k / max(1, len(ivs) - 1))
            left[start:start + m] += pad * (1 - pan)
            right[start:start + m] += pad * pan
        for q in range(8 if style == 'drive' else 4):     # bass pulse on beats (eighths when driving)
            s = start + int(q * bar / (8 if style == 'drive' else 4))
            m = min(int(0.45 * beat * SR), n - s)
            if m <= 0:
                break
            t = np.arange(m) / SR
            bass = np.tanh(1.5 * np.sin(2 * np.pi * hz(36 + root) * t)) * np.exp(-t * 5) * 0.16
            left[s:s + m] += bass
            right[s:s + m] += bass
        notes = [48 + 24 + root + iv for iv in ivs] + [48 + 36 + root]
        for q in range(8):                                  # quiet pluck arpeggio in eighths
            s = start + int(q * bar / 8)
            m = min(int(0.6 * SR), n - s)
            if m <= 0:
                break
            t = np.arange(m) / SR
            f = hz(notes[q % len(notes)])
            pl = (np.sin(2 * np.pi * f * t) + 0.3 * np.sin(4 * np.pi * f * t)) * np.exp(-t * 7) * 0.035
            (left if q % 2 else right)[s:s + m] += pl
            (right if q % 2 else left)[s:s + m] += pl * 0.5
        if style == 'drive':
            for q in range(4):
                s = start + int(q * bar / 4)
                m = min(int(0.3 * SR), n - s)
                if m <= 0:
                    break
                t = np.arange(m) / SR
                kick = np.sin(2 * np.pi * (50 + 90 * np.exp(-t * 30)) * t) * np.exp(-t * 12) * 0.22
                left[s:s + m] += kick
                right[s:s + m] += kick
                h = s + int(bar / 8)
                m = min(int(0.05 * SR), n - h)
                if m > 0:
                    hat = np.diff(rng.standard_normal(m + 1)) * np.exp(-np.arange(m) / SR * 80) * 0.02
                    left[h:h + m] += hat
                    right[h:h + m] += hat
    out = np.stack([lowpass(left, 6000), lowpass(right, 6000)], axis=1)
    out *= env(n, 1.0, 2.0)[:, None]
    peak = np.abs(out).max() or 1
    return (out / peak * 0.35).astype(np.float32)          # about -18 LUFS for this material


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--duration', type=float, required=True)
    ap.add_argument('--out', required=True)
    ap.add_argument('--tempo', type=float, default=92)
    ap.add_argument('--chords', default='Fmaj7,G,C,Am7')
    ap.add_argument('--style', choices=('calm', 'drive'), default='calm')
    ap.add_argument('--seed', type=int, default=1)
    a = ap.parse_args()
    import soundfile as sf
    sf.write(a.out, make(a.duration, a.tempo, a.chords.split(','), a.style, a.seed), SR)
    print(f'✓ {a.out} · {a.duration:.1f} s · {a.tempo:g} bpm · {a.chords} · {a.style}')


if __name__ == '__main__':
    for _s in (sys.stdout, sys.stderr):   # ✓, ✗, Vietnamese and paths on any console code page, piped or not
        getattr(_s, 'reconfigure', lambda **k: None)(encoding='utf-8', errors='replace')
    main()
