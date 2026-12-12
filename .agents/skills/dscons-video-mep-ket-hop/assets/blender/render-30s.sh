#!/bin/sh
# The 30-second showcase in both frames: EEVEE base (32 samples) under the three.js lines layer, composited and finished
# with music (specs 50 = 16:9, 51 = 9:16). Resumable like main-render.sh. Progress in renders/blender/tl30.log.
#   sh tools/blender/render-30s.sh        (BLENDER=<blender.exe> when it is not 5.3 under Program Files)
cd "$(dirname "$0")/../.." || exit 1
# render_page.py: the project's own copy in tools/ when there is one, else the editor skill's
RP="$PWD/tools/render_page.py"; [ -f "$RP" ] || RP="$(python -X utf8 tools/skills_dir.py)/render_page.py"
B="${BLENDER:-/c/Program Files/Blender Foundation/Blender 5.3/blender.exe}"
LOG=renders/blender/tl30.log
done_() { grep -q "DONE $1 " $LOG 2>/dev/null; }
echo "start $(date +%T)" >> $LOG

for v in wide tall; do
  page=tl30-lines.html; [ $v = tall ] && page=tl30t-lines.html
  out=renders/blender/eevee-30-$v
  mkdir -p $out
  if ! done_ lines-$v; then   # the lines layer beside Blender
    (cd video && PYTHONIOENCODING=utf-8 python -X utf8 -B "$RP" $page --transparent --workers 1 --out ../renders/tl30-$v-lines.mov 2>&1 | tail -1 | sed "s/^/lines-$v /" >> ../$LOG \
      && echo "DONE lines-$v $(date +%T)" >> ../$LOG) &
  fi
  tries=0
  while [ "$(ls $out | wc -l)" -lt 900 ] && [ $tries -lt 6 ]; do
    "$B" -b renders/blender/tl30-$v.blend -P tools/blender/render.py -- --engine EEVEE --samples 32 --out $out --frames 1-900 2>&1 \
      | grep --line-buffered -E "FRAME|Error" | sed -u "s/^/eevee-$v /" >> $LOG
    tries=$((tries + 1))
  done
  [ "$(ls $out | wc -l)" -ge 900 ] && echo "DONE eevee-$v $(date +%T)" >> $LOG
  wait
  if done_ eevee-$v && done_ lines-$v && ! done_ finish-$v; then
    spec=50-trinh-dien-30s-16x9; [ $v = tall ] && spec=51-trinh-dien-30s-9x16
    ffmpeg -v error -y -framerate 30 -start_number 1 -i $out/f_%04d.png -i renders/tl30-$v-lines.mov -filter_complex "[0][1]overlay=format=auto" \
      -c:v libx264 -preset slow -crf 14 -pix_fmt yuv420p -r 30 renders/tl30-$v.mp4 >> $LOG 2>&1 \
    && (cd tools && PYTHONIOENCODING=utf-8 python -X utf8 finish_video.py ../specs/$spec.json | tail -1) >> $LOG 2>&1 \
    && echo "DONE finish-$v $(date +%T)" >> $LOG
  fi
done
