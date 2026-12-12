"""Mix the film's sound: click/whoosh/bell cues from the page's events, plus an optional music track, into one WAV.

Events come from the page:  node render.mjs --root page --data EV --out ev.json   (window.EV: [{t, sound}])
Sounds are free (Kenney Interface Sounds, CC0) in assets/page/assets/: click_002, click_003, click_005, cloth1, impactBell_heavy_002.
Usage: python make_audio.py --ev ev.json --duration 60 --sfx <folder with the .ogg files> --out mix.wav [--music track.mp3] [--music-lufs -19]
The music is normalised to --music-lufs and faded in and out; its drop should land on the call-to-action press (TIMELINE.CTA_CLICK).
Final loudness (-14 LUFS) is set by finish.py. Needs: Python 3.10+, numpy, ffmpeg.
"""
import argparse
import json
import os
import subprocess
import sys
import wave

import numpy as np

SR = 44100
p = argparse.ArgumentParser()
p.add_argument('--ev', required=True); p.add_argument('--duration', type=float, required=True); p.add_argument('--sfx', required=True)
p.add_argument('--out', required=True); p.add_argument('--music'); p.add_argument('--music-lufs', type=float, default=-19.0)
a = p.parse_args()


def decode(path, af=None, channels=1):
    cmd = ['ffmpeg', '-v', 'error', '-i', path] + (['-af', af] if af else []) + ['-f', 'f32le', '-ac', str(channels), '-ar', str(SR), '-']
    raw = subprocess.run(cmd, capture_output=True, check=True).stdout
    x = np.frombuffer(raw, np.float32).copy()            # writable: the music gets fades applied in place
    return x.reshape(-1, channels) if channels > 1 else x


cache = {}
def sound(name):
    if name not in cache:
        f = os.path.join(a.sfx, name)
        if not os.path.exists(f):
            sys.exit(f'missing sound file: {f}')
        x = decode(f)
        cache[name] = x / max(1e-9, float(np.abs(x).max()))      # peak 1.0, level set per cue
    return cache[name]


# event name -> [(file, peak dB)]; two clicks alternate so a run of clicks does not sound like one sample
CUES = {'click': [[('click_002.ogg', -24)], [('click_003.ogg', -24)]],
        'snap': [[('click_005.ogg', -22)]],
        'whoosh-soft': [[('cloth1.ogg', -21)]], 'laser': [[('cloth1.ogg', -19)]],
        'click-big': [[('impactBell_heavy_002.ogg', -13), ('click_005.ogg', -17)]]}
n = int(a.duration * SR)
mix = np.zeros(n, np.float32)
used = {}
for e in json.load(open(a.ev, encoding='utf8')):
    opts = CUES.get(e['sound'])
    if not opts:
        continue
    k = used[e['sound']] = used.get(e['sound'], -1) + 1
    for f, db in opts[k % len(opts)]:
        x = sound(f) * 10 ** (db / 20)
        i = int(e['t'] * SR)
        if i >= n:
            continue
        j = min(n, i + len(x))
        mix[i:j] += x[:j - i]
print('cues:', {s: c + 1 for s, c in used.items()})

stereo = np.stack([mix, mix], axis=1)
if a.music:
    m = decode(a.music, af=f'loudnorm=I={a.music_lufs}:TP=-2:LRA=11', channels=2)[:n]
    fade_in, fade_out = int(0.5 * SR), int(1.5 * SR)
    m[:fade_in] *= np.linspace(0, 1, min(fade_in, len(m)))[:, None]
    m[-fade_out:] *= np.linspace(1, 0, min(fade_out, len(m)))[:, None]
    stereo[:len(m)] += m
    print('music:', os.path.basename(a.music), f'{len(m) / SR:.1f} s')
peak = float(np.abs(stereo).max())
if peak > 0.95:
    stereo *= 0.95 / peak
pcm = (np.clip(stereo, -1, 1) * 32767).astype('<i2')
os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
with wave.open(a.out, 'wb') as w:
    w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes(pcm.tobytes())
print(f'{a.out}: {a.duration:.1f} s, peak {20 * np.log10(max(peak, 1e-9)):.1f} dBFS before the final loudness step')
