"""Finish one silent render into a delivered video with the edit-video skill: VieNeu voice lines,
captions, sound effects, music bed, -14 LUFS. This file only loads that skill's finisher so the project keeps one name
for it (voice_layout.py imports voice_file, prepare_voices and duration from here).

    python finish_video.py <spec.json>

The skill is found by skills_dir.py (skills-path.txt written by new_project.py; VMEP_EDIT_VIDEO overrides it).
"""
import importlib.util, os, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from skills_dir import edit_video  # noqa: E402

ED = edit_video()
if not os.path.exists(os.path.join(ED, 'finish_video.py')):
    sys.exit(f'edit-video is not found ({ED}): run new_project.py again on this project (it rewrites '
             f'skills-path.txt), or set VMEP_EDIT_VIDEO to the skill\'s scripts folder')
sys.path.insert(0, ED)
_spec = importlib.util.spec_from_file_location('edit_video_finish', os.path.join(ED, 'finish_video.py'))
_mod = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_mod)
voice_file, prepare_voices, duration, main = _mod.voice_file, _mod.prepare_voices, _mod.duration, _mod.main

if __name__ == '__main__':
    for _s in (sys.stdout, sys.stderr):   # ✓, ✗, Vietnamese and paths on any console code page, piped or not
        getattr(_s, 'reconfigure', lambda **k: None)(encoding='utf-8', errors='replace')
    main(sys.argv[1])
