#!/bin/sh
# The combined showcase: EEVEE frames in Revit colours (eevee-revit) under the three.js lines layer (l5-lines.html:
# edges hidden where a face is in front, a halo on the system being built, name labels, and the film's texts), with music.
#   sh tools/blender/combined.sh        (from studio/; progress in renders/blender/combined.log)
#   WORKERS=1 sh tools/blender/combined.sh   (gentler, while the machine is in use)
cd "$(dirname "$0")/../.." || exit 1
LOG=renders/blender/combined.log
echo "start $(date +%T)" >> $LOG
python -X utf8 "$(python -X utf8 tools/skills_dir.py)/render_page.py" video/l5-lines.html --transparent --workers "${WORKERS:-3}" --out renders/l5-lines.mov 2>&1 | tail -2 >> $LOG
ffmpeg -v error -y -framerate 30 -start_number 1 -i renders/blender/eevee-revit/f_%04d.png -i renders/l5-lines.mov \
  -filter_complex "[0][1]overlay=format=auto" -c:v libx264 -preset slow -crf 15 -pix_fmt yuv420p -r 30 renders/l5-ket-hop.mp4 >> $LOG 2>&1
(cd tools && PYTHONIOENCODING=utf-8 python -X utf8 finish_video.py ../specs/33-trinh-dien-ket-hop-16x9.json | tail -1) >> $LOG 2>&1
echo "DONE combined $(date +%T)" >> $LOG
