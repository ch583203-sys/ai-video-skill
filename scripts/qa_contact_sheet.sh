#!/usr/bin/env bash
# qa_contact_sheet.sh - automated QA gate for a rendered video.
# Usage: scripts/qa_contact_sheet.sh input.mp4 [output_sheet.jpg]
# Produces a 3x3 timestamped contact sheet and prints stream/audio diagnostics.
# Exit codes: 0 = pass, 1 = usage/tooling error, 2 = QA warnings found.
set -euo pipefail

if [[ $# -lt 1 || ! -f "$1" ]]; then
  echo "Usage: $0 input.mp4 [output_sheet.jpg]" >&2
  exit 1
fi
for t in ffmpeg ffprobe awk; do
  command -v "$t" >/dev/null || { echo "$t not found in PATH" >&2; exit 1; }
done

IN="$1"
OUT="${2:-${IN%.*}_contact.jpg}"
WARN=0
warn() { echo "WARN: $*"; WARN=1; }

probe() { ffprobe -v error "$@" -of default=noprint_wrappers=1:nokey=1 "$IN" 2>/dev/null | head -n1 || true; }

DUR=$(probe -show_entries format=duration)
W=$(probe -select_streams v:0 -show_entries stream=width)
H=$(probe -select_streams v:0 -show_entries stream=height)
FPS_RAW=$(probe -select_streams v:0 -show_entries stream=avg_frame_rate)
VCODEC=$(probe -select_streams v:0 -show_entries stream=codec_name)
VDUR=$(probe -select_streams v:0 -show_entries stream=duration)
ACODEC=$(probe -select_streams a:0 -show_entries stream=codec_name)
ASR=$(probe -select_streams a:0 -show_entries stream=sample_rate)
ACH=$(probe -select_streams a:0 -show_entries stream=channels)
ADUR=$(probe -select_streams a:0 -show_entries stream=duration)
FPS=$(awk -v r="$FPS_RAW" 'BEGIN{split(r,a,"/"); if (a[2]+0>0) printf "%.2f", a[1]/a[2]; else print r}')

echo "=== QA REPORT: $IN ==="
printf "Duration   : %.2fs\n" "${DUR:-0}"
echo "Resolution : ${W:-?}x${H:-?}"
echo "FPS        : $FPS"
echo "Video codec: ${VCODEC:-none}"

[[ -z "${VCODEC:-}" ]] && warn "no video stream found"
awk -v f="$FPS" 'BEGIN{exit !(f+0>0 && f+0<24)}' && warn "fps below 24 ($FPS)"

if [[ -z "${ACODEC:-}" ]]; then
  echo "Audio codec: none"
  warn "NO AUDIO STREAM - add music/voiceover, or confirm a silent video is intended"
else
  echo "Audio codec: $ACODEC | ${ASR:-?} Hz | ${ACH:-?} ch"
  if [[ -n "${VDUR:-}" && -n "${ADUR:-}" && "$VDUR" != "N/A" && "$ADUR" != "N/A" ]]; then
    DRIFT=$(awk -v v="$VDUR" -v a="$ADUR" 'BEGIN{d=v-a; if(d<0)d=-d; printf "%.2f", d}')
    echo "A/V drift  : ${DRIFT}s"
    awk -v d="$DRIFT" 'BEGIN{exit !(d>0.5)}' && warn "audio and video durations differ by ${DRIFT}s (desync or truncated track)"
  fi
  VOL=$(ffmpeg -hide_banner -nostats -i "$IN" -vn -af volumedetect -f null - 2>&1 | grep -E "mean_volume|max_volume" || true)
  MEAN=$(echo "$VOL" | sed -n 's/.*mean_volume: *\(-\{0,1\}[0-9.]*\) dB.*/\1/p')
  MAXV=$(echo "$VOL" | sed -n 's/.*max_volume: *\(-\{0,1\}[0-9.]*\) dB.*/\1/p')
  echo "Volume     : mean ${MEAN:-n/a} dB | max ${MAXV:-n/a} dB"
  if [[ -n "$MEAN" ]]; then
    if awk -v m="$MEAN" 'BEGIN{exit !(m<-40)}'; then warn "audio is essentially silent (mean ${MEAN} dB)"
    elif awk -v m="$MEAN" 'BEGIN{exit !(m<-30)}'; then warn "audio very quiet (mean ${MEAN} dB)"; fi
  fi
  if [[ -n "$MAXV" ]] && awk -v m="$MAXV" 'BEGIN{exit !(m>=-0.1)}'; then
    warn "possible clipping (max ${MAXV} dB)"
  fi
fi

# 3x3 contact sheet: nine evenly spaced frames with burned-in timestamps.
FONT=""
for f in /usr/share/fonts/truetype/dejavu/DejaVuSans.ttf /usr/share/fonts/dejavu/DejaVuSans.ttf \
         /System/Library/Fonts/Supplemental/Arial.ttf /Library/Fonts/Arial.ttf; do
  [[ -f "$f" ]] && FONT="$f" && break
done

TMP=$(mktemp -d); trap 'rm -rf "$TMP"' EXIT
for i in 0 1 2 3 4 5 6 7 8; do
  T=$(awk -v d="$DUR" -v i="$i" 'BEGIN{printf "%.3f", d*(i+0.5)/9}')
  LABEL=$(awk -v t="$T" 'BEGIN{printf "%05.2fs", t}')
  VF="scale=480:-2"
  if [[ -n "$FONT" ]]; then
    VF="$VF,drawtext=fontfile=$FONT:text='$LABEL':x=8:y=8:fontsize=22:fontcolor=white:box=1:boxcolor=black@0.6:boxborderw=5"
  fi
  ffmpeg -hide_banner -loglevel error -y -ss "$T" -i "$IN" -frames:v 1 -vf "$VF" "$TMP/f$i.png"
done
ffmpeg -hide_banner -loglevel error -y -start_number 0 -i "$TMP/f%d.png" \
  -vf "tile=3x3:padding=4:color=black" -frames:v 1 -q:v 3 "$OUT"
echo "Contact sheet: $OUT"

if [[ $WARN -eq 0 ]]; then
  echo "RESULT: PASS (now LOOK at the contact sheet for garbled faces/text before delivering)"
  exit 0
fi
echo "RESULT: WARNINGS - fix or justify every WARN above before delivering"
exit 2
