#!/bin/sh
# "9 ngày, 9 lớp": the EEVEE base in Revit's filter colours (32 samples) under the three.js lines layer, then finished with
# voice, music and captions twice: the film at its own speed (41) and 1.12x faster (40). Resumable: frames on disk are
# skipped and a step already marked DONE in the log is skipped too. Progress in renders/blender/tl9.log.
#   sh tools/blender/main-render.sh        (from anywhere; BLENDER=<blender.exe> when it is not 5.3 under Program Files)
cd "$(dirname "$0")/../.." || exit 1
# render_page.py: the project's own copy in tools/ when there is one, else the editor skill's
RP="$PWD/tools/render_page.py"; [ -f "$RP" ] || RP="$(python -X utf8 tools/skills_dir.py)/render_page.py"
B="${BLENDER:-/c/Program Files/Blender Foundation/Blender 5.3/blender.exe}"
LOG=renders/blender/tl9.log
OUT=renders/blender/eevee-tl9
FRAMES=8502
mkdir -p renders/blender "$OUT"
done_() { grep -q "DONE $1 " $LOG 2>/dev/null; }
echo "start $(date +%T)" >> $LOG

if ! done_ lines; then   # the lines layer beside Blender: it only needs a little of the graphics card
  (cd video && PYTHONIOENCODING=utf-8 python -X utf8 -B "$RP" tl9-lines.html --transparent --workers 1 --out ../renders/tl9-lines.mov 2>&1 | tail -2 | sed 's/^/lines /' >> ../$LOG \
    && echo "DONE lines $(date +%T)" >> ../$LOG) &
fi

tries=0
while [ "$(ls $OUT | wc -l)" -lt $FRAMES ] && [ $tries -lt 8 ]; do   # a crash mid-way only costs the frame in progress
  "$B" -b renders/blender/tl9-revit.blend -P tools/blender/render.py -- --engine EEVEE --samples 32 --out $OUT --frames 1-$FRAMES 2>&1 \
    | grep --line-buffered -E "FRAME|Error" | sed -u "s/^/eevee /" >> $LOG
  tries=$((tries + 1))
done
[ "$(ls $OUT | wc -l)" -ge $FRAMES ] && echo "DONE eevee $(date +%T)" >> $LOG
wait
if done_ eevee && done_ lines; then
  if ! done_ composite; then
    ffmpeg -v error -y -framerate 30 -start_number 1 -i $OUT/f_%04d.png -i renders/tl9-lines.mov -filter_complex "[0][1]overlay=format=auto" \
      -c:v libx264 -preset slow -crf 14 -pix_fmt yuv420p -r 30 renders/tl9-ket-hop.mp4 >> $LOG 2>&1 \
    && ffmpeg -v error -y -i renders/tl9-ket-hop.mp4 -vf "setpts=PTS/1.12,fps=30" -c:v libx264 -preset slow -crf 14 -pix_fmt yuv420p -an \
      renders/tl9-ket-hop-x1.12.mp4 >> $LOG 2>&1 \
    && echo "DONE composite $(date +%T)" >> $LOG
  fi
  if done_ composite && ! done_ finish; then
    (cd tools && for s in 40-tach-lop-9-ngay-x1.12-16x9 41-tach-lop-9-ngay-16x9; do PYTHONIOENCODING=utf-8 python -X utf8 finish_video.py ../specs/$s.json | tail -1; done) >> $LOG 2>&1 \
    && echo "DONE finish $(date +%T)" >> $LOG
  fi
fi
