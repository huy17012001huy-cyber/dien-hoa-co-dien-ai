"""Where the editor skill's scripts are (render_page.py, finish_video.py, voice.py), for the tools of this project.

    python studio/tools/skills_dir.py          # prints the folder, with no newline (for E=$(...) in sh)

Order: the folder in VMEP_EDIT_VIDEO; else the skills folder that new_project.py wrote into <project>/skills-path.txt
(wherever the skills are installed, for any AI); else the first user skills folder below that holds the editor
(projects made before skills-path.txt). The path is returned even when it does not exist, so callers keep their own
message.
"""
import os, sys

PROJECT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
SKILLS_FILE = 'skills-path.txt'
USER_SKILLS = ('~/.agents/skills', '~/.gemini/config/skills', '~/.gemini/antigravity/skills')
EDITOR = os.path.join('edit-video', 'scripts')


def edit_video(project=PROJECT):
    env = os.environ.get('VMEP_EDIT_VIDEO')
    if env:
        return env
    path_file = os.path.join(project, SKILLS_FILE)
    if os.path.isfile(path_file):
        with open(path_file, encoding='utf-8') as f:
            skills = f.read().strip()
        if skills:
            return os.path.join(skills, EDITOR)
    found = [os.path.join(os.path.expanduser(d), EDITOR) for d in USER_SKILLS]
    return next((d for d in found if os.path.isdir(d)), found[0])


if __name__ == '__main__':
    for _s in (sys.stdout, sys.stderr):   # ✓, ✗, Vietnamese and paths on any console code page, piped or not
        getattr(_s, 'reconfigure', lambda **k: None)(encoding='utf-8', errors='replace')
    sys.stdout.write(edit_video())
