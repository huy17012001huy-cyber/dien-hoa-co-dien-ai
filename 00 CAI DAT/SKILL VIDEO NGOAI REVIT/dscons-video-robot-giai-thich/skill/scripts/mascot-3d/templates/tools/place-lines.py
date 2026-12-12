"""D8: place the narration lines on the measured voice (run after build-vo.py, before make-vo-data.py and music.py).

Usage: reelcrew python tools/place-lines.py <project-dir>
Reads vo/words.json (each line's measured length) and writes script.json `at` for every line and `duration`, and
story.js `duration` and `window.MUSIC.drop` (the beat is kept; music.py later writes the measured beat and drop). Rules, the same as
story.js uses: M01 at 0.9; the drop 2.0 s after M01 ends (the reveal starts 1.8 s before it); M02 0.1 s after the drop;
then 0.45 s between lines of one scene and 0.9 s before a line that opens a scene (M03, M05, M07, M08, M09); the film
ends 3.0 s after M09.
"""
import json
import re
import sys
from pathlib import Path

proj = Path(sys.argv[1]).expanduser().resolve()
script = json.load(open(proj / "script.json", encoding="utf-8-sig"))
words = json.load(open(proj / "vo/words.json", encoding="utf-8-sig"))
OPENS = {"M03", "M05", "M07", "M08", "M09"}
lines = script["lines"]
lines[0]["at"] = 0.9
end = 0.9 + words[lines[0]["id"]]["dur"]
drop = round(end + 2.0, 3)
for l in lines[1:]:
    l["at"] = round(drop + 0.1, 3) if l["id"] == "M02" else round(end + (0.9 if l["id"] in OPENS else 0.45), 3)
    end = l["at"] + words[l["id"]]["dur"]
    print(f"{l['id']} at {l['at']:6.2f}  ends {end:6.2f}")
script["duration"] = round(end + 3.0, 1)
(proj / "script.json").write_text(json.dumps(script, ensure_ascii=False, indent=1) + "\n", encoding="utf8")
story = proj / "story.js"
text = story.read_text(encoding="utf8")
text = re.sub(r"(window\.MUSIC\s*=\s*\{\s*beat:\s*[\d.]+,\s*drop:\s*)[\d.]+(\s*\};)", rf"\g<1>{drop}\g<2>", text, count=1)
text = re.sub(r"(\n\s*duration:\s*)[\d.]+", rf"\g<1>{script['duration']}", text, count=1)
story.write_text(text, encoding="utf8")
print(f"drop {drop}s, duration {script['duration']}s → script.json, story.js; next: make-vo-data.py, then music.py --synth")
