"""Lay a narrated video out from its measured voice lines: make each line (offline VieNeu, cached), place the lines one
after another inside their sections, then write the page timeline (a JS module) and the finish spec used by
finish_video.py. Sound cues may be anchored to a section start: {"file": ..., "at": "<section id>", "plus": 0.1, "vol": ..}.

    python voice_layout.py <script.json>

script.json: { "voice": "Hải Đăng", "gap": 1.0, "tail": 1.6, "end_hold": 3.5, "timeline": "../video/x-timeline.js",
  "sections": [{ "id", "lead", "tail", "min" (s, at least), "lines": [[spoken, caption | null, at (s into the section, optional)], ...], ...any extra keys passed to the page }],
  "finish": { "video", "size", "out", "captions", "sfx", "bed" } }
"""
import json, os, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from finish_video import voice_file, prepare_voices, duration


def main(path):
    root = os.path.dirname(os.path.abspath(path))
    s = json.load(open(path, encoding='utf-8'))
    cache = os.path.join(root, 'voice', 'cache')
    os.makedirs(cache, exist_ok=True)
    prepare_voices(cache, s['voice'], [line[0] for sec in s['sections'] for line in sec['lines']])   # one model load
    gap, tail = s.get('gap', 1.0), s.get('tail', 1.6)
    t, sections, lines = 0.0, [], []
    for sec in s['sections']:
        start = t
        t += sec.get('lead', 0.8)
        for spoken, caption, *at in sec['lines']:
            if at:   # a line placed at least `at` s into its section (e.g. when the camera walks inside)
                t = max(t, start + at[0])
            d = duration(voice_file(cache, s['voice'], spoken))
            lines.append({'t': round(t, 2), 'end': round(t + d, 2), 'text': spoken, 'caption': caption or spoken, 'section': sec['id']})
            t += d + gap
        t += sec.get('tail', tail) - gap
        t = max(t, start + sec.get('min', 0))   # a section can hold longer than its lines, for slow camera moves
        extra = {k: v for k, v in sec.items() if k not in ('lines', 'lead', 'tail', 'min')}
        sections.append({**extra, 't': round(start, 2), 'end': round(t, 2)})
    total = round(t - s['sections'][-1].get('tail', tail) + s.get('end_hold', 3.0), 1)   # last line end + hold
    sections[-1]['end'] = total
    timeline = {'DURATION': total, 'SECTIONS': sections, 'LINES': lines}
    with open(os.path.join(root, s['timeline']), 'w', encoding='utf-8') as f:
        f.write(f'// Written by studio/tools/voice_layout.py from {os.path.basename(path)}; edit the script, not this file.\n')
        for k, v in timeline.items():
            f.write(f'export const {k} = {json.dumps(v, ensure_ascii=False)};\n')
    fin = s.get('finish')
    if fin:
        sec_t = {x['id']: x['t'] for x in sections}
        sfx = [{'file': c['file'], 't': round(sec_t[c['at']] + c.get('plus', 0) if 'at' in c else c['t'], 2), 'vol': c['vol']} for c in fin.get('sfx', [])]
        spec = {**{k: v for k, v in fin.items() if k not in ('sfx', 'spec', 'variants')}, 'duration': total, 'sfx': sfx,
                'voice': {'name': s['voice'], 'lines': [{'t': x['t'], 'text': x['text'], 'caption': x['caption']} for x in lines]}}
        json.dump(spec, open(os.path.join(root, fin['spec']), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
        for var in fin.get('variants', []):   # the same sound on another frame: { spec, video, size, out, captions? }
            other = {**{k: v for k, v in spec.items() if k != 'captions'}, **{k: v for k, v in var.items() if k != 'spec'}}
            json.dump(other, open(os.path.join(root, var['spec']), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print(f'{os.path.basename(path)}: {total}s, {len(lines)} lines')
    for x in sections:
        print(f"  {x['id']:10} {x['t']:7.2f} - {x['end']:7.2f}")


if __name__ == '__main__':
    for _s in (sys.stdout, sys.stderr):   # ✓, ✗, Vietnamese and paths on any console code page, piped or not
        getattr(_s, 'reconfigure', lambda **k: None)(encoding='utf-8', errors='replace')
    main(sys.argv[1])
