#!/bin/sh
# The EEVEE base of the showcase in Revit's filter colours, laid under the texts (l5-overlay.mov) and finished with
# music. Resumable: frames on disk are skipped and a step already marked DONE in the log is skipped too.
#   sh tools/blender/overnight.sh        (from studio/; progress in renders/blender/overnight.log)
#   BLENDER=<path to blender.exe> when Blender is not 5.3 under Program Files
cd "$(dirname "$0")/../.." || exit 1
B="${BLENDER:-/c/Program Files/Blender Foundation/Blender 5.3/blender.exe}"
LOG=renders/blender/overnight.log
mkdir -p renders/blender
done_() { grep -q "DONE $1 " $LOG 2>/dev/null; }

if ! done_ eevee-revit; then
  "$B" -b renders/blender/l5-revit.blend -P tools/blender/render.py -- --engine EEVEE --samples 16 --out renders/blender/eevee-revit --frames 1-1800 2>&1 \
    | grep --line-buffered -E "FRAME|Error" | sed -u "s/^/eevee-revit /" >> $LOG
  ffmpeg -v error -y -framerate 30 -start_number 1 -i renders/blender/eevee-revit/f_%04d.png -i renders/l5-overlay.mov \
    -filter_complex "[0][1]overlay=format=auto" -c:v libx264 -preset slow -crf 15 -pix_fmt yuv420p -r 30 renders/l5-eevee-revit.mp4 >> $LOG 2>&1
  (cd tools && PYTHONIOENCODING=utf-8 python -X utf8 finish_video.py ../specs/31-trinh-dien-eevee-mau-revit-16x9.json | tail -1) >> $LOG 2>&1
  echo "DONE eevee-revit $(date +%T)" >> $LOG
fi
