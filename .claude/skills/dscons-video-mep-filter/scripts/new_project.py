"""Start a video project from this skill's template: the scene tools, the three.js engine, the five page genres, and
optionally the Blender tools (dscons-video-mep-blender) and the combined layer (dscons-video-mep-ket-hop).
Existing files are never overwritten unless --force.

    python new_project.py <project folder> [--with blender,ket-hop] [--force]

Layout made:  <project>/mep-video.json, tools/ (FBX + Revit colours → scene), scene/ (data), studio/video (pages),
studio/tools, studio/specs, studio/audio, studio/renders, studio/final, and skills-path.txt (the folder these skills are
installed in, rewritten on every run, so the project's tools find the editor skill wherever the AI keeps its skills).
"""
import argparse, os, shutil, sys

HERE = os.path.dirname(os.path.abspath(__file__))
SKILLS = os.path.dirname(os.path.dirname(HERE))
TEMPLATE = os.path.join(os.path.dirname(HERE), 'assets', 'project')
EXTRAS = {'blender': 'dscons-video-mep-blender', 'ket-hop': 'dscons-video-mep-ket-hop'}
SKILLS_FILE = 'skills-path.txt'   # read by studio/tools/skills_dir.py


def copy_tree(src, dst, force):
    made, kept = 0, 0
    for base, _, files in os.walk(src):
        rel = os.path.relpath(base, src)
        for f in files:
            if f.endswith('.pyc'):
                continue
            target = os.path.join(dst, rel, f)
            if os.path.exists(target) and not force:
                kept += 1
                continue
            os.makedirs(os.path.dirname(target), exist_ok=True)
            shutil.copy2(os.path.join(base, f), target)
            made += 1
    return made, kept


def write_skills_path(dst, skills=SKILLS):
    """Record where the skills are; derived, not the user's: always rewritten."""
    with open(os.path.join(dst, SKILLS_FILE), 'w', encoding='utf-8', newline='\n') as f:
        f.write(skills + '\n')


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('project')
    ap.add_argument('--with', dest='extras', default='')
    ap.add_argument('--force', action='store_true')
    a = ap.parse_args()
    dst = os.path.abspath(a.project)
    made, kept = copy_tree(TEMPLATE, dst, a.force)
    for name in filter(None, a.extras.split(',')):
        if name not in EXTRAS:
            sys.exit(f'unknown extra {name!r}: use {", ".join(EXTRAS)}')
        assets = os.path.join(SKILLS, EXTRAS[name], 'assets')
        if not os.path.isdir(assets):
            sys.exit(f'skill {EXTRAS[name]} is not installed next to this one ({assets})')
        m, k = copy_tree(os.path.join(assets, 'blender'), os.path.join(dst, 'studio', 'tools', 'blender'), a.force)
        m2, k2 = copy_tree(os.path.join(assets, 'specs'), os.path.join(dst, 'studio', 'specs'), a.force)
        made, kept = made + m + m2, kept + k + k2
    for d in ('scene/revit-readback', 'studio/audio', 'studio/renders', 'studio/final'):
        os.makedirs(os.path.join(dst, d), exist_ok=True)
    write_skills_path(dst)
    print(f'✓ {dst}: {made} file(s) copied, {kept} already there and kept')


if __name__ == '__main__':
    for _s in (sys.stdout, sys.stderr):   # ✓, ✗, Vietnamese and paths on any console code page, piped or not
        getattr(_s, 'reconfigure', lambda **k: None)(encoding='utf-8', errors='replace')
    main()
