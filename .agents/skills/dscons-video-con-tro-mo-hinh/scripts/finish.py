"""Frames -> the finished MP4: H.264 in one encode, an optional faint centred logo (watermark), the mix at -14 LUFS.

Usage: python finish.py --frames <folder of 00000.jpg|png> --fps 30 --out film.mp4 [--audio mix.wav] [--crf 14]
         [--logo logo.png --logo-opacity 0.25 --logo-width 0.19 --logo-fade-start 51.8 --logo-fade-dur 0.6]
The logo sits in the centre of the frame at the given opacity and width (fraction of the frame width) and fades out from
--logo-fade-start (use the closing-card time, TIMELINE.END_IN minus 0.4 s) so the call-to-action card stays clean.
Colour: JPEG/PNG frames are RGB; the video is tagged BT.709, limited range, which is what players and phones expect.
Needs: Python 3.10+, ffmpeg and ffprobe.
"""
import argparse
import glob
import json
import os
import re
import subprocess
import sys

p = argparse.ArgumentParser()
p.add_argument('--frames', required=True); p.add_argument('--fps', type=float, default=30); p.add_argument('--out', required=True)
p.add_argument('--audio'); p.add_argument('--audio-start', type=float, default=0, help='seconds into the mix where these frames start (a partial render: render.mjs --from)')
p.add_argument('--crf', type=int, default=14); p.add_argument('--lufs', type=float, default=-14.0)
p.add_argument('--logo'); p.add_argument('--logo-opacity', type=float, default=0.25); p.add_argument('--logo-width', type=float, default=0.19)
p.add_argument('--logo-fade-start', type=float); p.add_argument('--logo-fade-dur', type=float, default=0.6)
a = p.parse_args()


def run(cmd, **kw):
    r = subprocess.run(cmd, capture_output=True, text=True, **kw)
    if r.returncode:
        sys.exit('ffmpeg failed:\n' + r.stderr[-1500:])
    return r


files = sorted(glob.glob(os.path.join(a.frames, '[0-9][0-9][0-9][0-9][0-9].*')))
if not files:
    sys.exit(f'no frames named 00000.jpg or 00000.png in {a.frames}')
ext = os.path.splitext(files[0])[1]
pattern = os.path.join(a.frames, '%05d' + ext)
size = run(['ffprobe', '-v', 'error', '-select_streams', 'v:0', '-show_entries', 'stream=width,height', '-of', 'csv=p=0', files[0]]).stdout.strip().split(',')
W, H = int(size[0]), int(size[1])
seconds = len(files) / a.fps
os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
video = a.out + '.video.mp4' if a.audio else a.out

# one encode: logo overlay (if any), then RGB -> BT.709 limited range
tail = 'format=rgb24,scale=out_color_matrix=bt709:out_range=tv,format=yuv420p'
cmd = ['ffmpeg', '-v', 'error', '-y', '-framerate', str(a.fps), '-i', pattern]
if a.logo:
    fade = f',fade=t=out:st={a.logo_fade_start}:d={a.logo_fade_dur}:alpha=1' if a.logo_fade_start is not None else ''
    cmd += ['-loop', '1', '-i', a.logo, '-filter_complex',
            f'[1:v]format=rgba{fade},colorchannelmixer=aa={a.logo_opacity},scale={round(W * a.logo_width)}:-1[wm];'
            f'[0:v][wm]overlay=(W-w)/2:(H-h)/2:shortest=1,{tail}']
else:
    cmd += ['-vf', tail]
cmd += ['-c:v', 'libx264', '-crf', str(a.crf), '-preset', 'medium', '-pix_fmt', 'yuv420p',
        '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-color_range', 'tv', '-an', video]
run(cmd)

if a.audio:
    # two-pass loudness: measure, then apply with the measured values (linear, so the sound is not squashed)
    meas = run(['ffmpeg', '-v', 'info', '-i', a.audio, '-af', f'loudnorm=I={a.lufs}:TP=-1:LRA=11:print_format=json', '-f', 'null', '-']).stderr
    m = json.loads(re.search(r'\{[^{}]*"input_i"[^{}]*\}', meas, re.S).group(0))
    af = (f'loudnorm=I={a.lufs}:TP=-1:LRA=11:measured_I={m["input_i"]}:measured_TP={m["input_tp"]}:measured_LRA={m["input_lra"]}'
          f':measured_thresh={m["input_thresh"]}:offset={m["target_offset"]}:linear=true')
    run(['ffmpeg', '-v', 'error', '-y', '-i', video, '-i', a.audio, '-af', f'{af},atrim=start={a.audio_start},asetpts=PTS-STARTPTS',
         '-map', '0:v', '-map', '1:a', '-c:v', 'copy',
         '-c:a', 'aac', '-b:a', '256k', '-t', f'{seconds:.3f}', a.out])
    os.remove(video)
    chk = run(['ffmpeg', '-v', 'info', '-i', a.out, '-af', f'loudnorm=I={a.lufs}:TP=-1:LRA=11:print_format=json', '-f', 'null', '-']).stderr
    got = json.loads(re.search(r'\{[^{}]*"input_i"[^{}]*\}', chk, re.S).group(0))
    print(f'loudness {got["input_i"]} LUFS (target {a.lufs}), true peak {got["input_tp"]} dBTP')
    if a.audio_start == 0 and abs(float(got['input_i']) - a.lufs) > 1.0:
        print(f'WARNING: {got["input_i"]} LUFS is not the target {a.lufs}. Short clicks alone are too sparse to reach it without clipping; '
              'add a music bed (make_audio.py --music) or accept the lower level and say so in the report.')

info = run(['ffprobe', '-v', 'error', '-show_entries', 'stream=codec_name,width,height,r_frame_rate:format=duration,size', '-of', 'default=nw=1', a.out]).stdout
print(info.strip().replace('\n', ' | '))
print(f'{a.out}: {os.path.getsize(a.out) / 1e6:.1f} MB')
