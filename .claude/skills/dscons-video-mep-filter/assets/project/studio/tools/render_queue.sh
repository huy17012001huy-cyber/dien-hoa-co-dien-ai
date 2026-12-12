#!/bin/sh
# Render pages and finish them one after another: render_queue.sh page:spec [page:spec ...] (paths from studio/).
# Each line of output names the delivered file, so a finished video can be sent while the next renders.
# Renders with the edit-video skill; WORKERS=1 keeps the machine usable meanwhile.
cd "$(dirname "$0")/.." || exit 1
E="$(python -X utf8 tools/skills_dir.py)"
for pair in "$@"; do
  page=${pair%%:*}; spec=${pair#*:}
  out=$(python -X utf8 -c "import json,sys;print(json.load(open(sys.argv[1],encoding='utf8'))['video'])" "specs/$spec")
  (cd video && python -X utf8 "$E/render_page.py" "$page" --out "../specs/$out" --workers "${WORKERS:-3}" >/dev/null 2>&1) || { echo "render failed: $page"; continue; }
  (cd tools && PYTHONIOENCODING=utf-8 python -X utf8 finish_video.py "../specs/$spec" | tail -1)
  date +%T
done
