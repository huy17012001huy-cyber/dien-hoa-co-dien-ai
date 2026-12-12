#!/bin/sh
# "9 ngày, 9 lớp" v2: EEVEE base (32 samples) under the three.js lines layer, finished with voice, music and captions at the
# film's own speed (spec 61) and 1.12x faster (spec 62). Resumable. Every step checks that its output really exists before
# it writes DONE (a pipe into tail hides a failing render). Progress: renders/blender/tl10.log.
#   sh tools/blender/render-tl10.sh        (BLENDER=<blender.exe> when it is not 5.3 under Program Files)
cd "$(dirname "$0")/../.." || exit 1
# render_page.py: the project's own copy in tools/ when there is one, else the editor skill's
RP="$PWD/tools/render_page.py"; [ -f "$RP" ] || RP="$(python -X utf8 tools/skills_dir.py)/render_page.py"
B="${BLENDER:-/c/Program Files/Blender Foundation/Blender 5.3/blender.exe}"
LOG=renders/blender/tl10.log
OUT=renders/blender/eevee-tl10
N=7032
mkdir -p renders/blender "$OUT"
done_() { grep -q "DONE $1 " $LOG 2>/dev/null; }
echo "start $(date +%T)" >> $LOG

if ! done_ lines; then   # the lines layer, started once Blender is rendering (page loads fail while Blender is loading its scene)
  (
    sleep 150
    for try in 1 2 3 4; do
      (cd video && PYTHONIOENCODING=utf-8 python -X utf8 -B "$RP" tl10-lines.html --transparent --workers 1 --out ../renders/tl10-lines.mov > ../renders/blender/lines.log 2>&1)
      if grep -q "✓" renders/blender/lines.log && [ -s renders/tl10-lines.mov ]; then echo "DONE lines $(date +%T)" >> $LOG; break; fi
      echo "lines attempt $try failed: $(tail -1 renders/blender/lines.log)" >> $LOG; sleep 60
    done
  ) &
fi

tries=0
while [ "$(ls $OUT | wc -l)" -lt $N ] && [ $tries -lt 8 ]; do   # a crash only costs the frame in progress
  "$B" -b renders/blender/tl10.blend -P tools/blender/render.py -- --engine EEVEE --samples 32 --out $OUT --frames 1-$N 2>&1 \
    | grep --line-buffered -E "FRAME|Error" | sed -u "s/^/eevee /" >> $LOG
  tries=$((tries + 1))
done
[ "$(ls $OUT | wc -l)" -ge $N ] && echo "DONE eevee $(date +%T)" >> $LOG
wait
if done_ eevee && done_ lines; then
  if ! done_ composite; then
    ffmpeg -v error -y -framerate 30 -start_number 1 -i $OUT/f_%04d.png -i renders/tl10-lines.mov -filter_complex "[0][1]overlay=format=auto" \
      -c:v libx264 -preset slow -crf 14 -pix_fmt yuv420p -r 30 renders/tl10-ket-hop.mp4 >> $LOG 2>&1
    if [ -s renders/tl10-ket-hop.mp4 ]; then
      ffmpeg -v error -y -i renders/tl10-ket-hop.mp4 -vf "setpts=PTS/1.12,fps=30" -c:v libx264 -preset slow -crf 14 -pix_fmt yuv420p -an \
        renders/tl10-ket-hop-x1.12.mp4 >> $LOG 2>&1
      [ -s renders/tl10-ket-hop-x1.12.mp4 ] && echo "DONE composite $(date +%T)" >> $LOG
    fi
  fi
  if done_ composite && ! done_ finish; then
    (cd tools && for s in 61-tach-lop-v2-16x9 62-tach-lop-v2-x1.12-16x9; do PYTHONIOENCODING=utf-8 python -X utf8 finish_video.py ../specs/$s.json | tail -1; done) >> $LOG 2>&1
    [ -s final/61-tach-lop-v2-16x9.mp4 ] && [ -s final/62-tach-lop-v2-x1.12-16x9.mp4 ] && echo "DONE finish $(date +%T)" >> $LOG
  fi
fi
