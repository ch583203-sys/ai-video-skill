#!/usr/bin/env bash
# burn_bilingual_subs.sh - burn clean, mobile-safe bilingual subtitles into a video.
# Usage: scripts/burn_bilingual_subs.sh input.mp4 subs.(srt|ass) [output.mp4]
#
# SRT convention for bilingual cues: line 1 = main language (e.g. Simplified Chinese),
# line 2 = small English line. The script converts SRT -> ASS so the main line is large
# and the second line smaller, both on a dark semi-transparent box.
# If you pass an .ass file it is burned as-is (your own styling wins).
#
# Env overrides: FONT_NAME (default: auto-detect CJK font), MAIN_PCT (main font size as %
# of video height, default 5.2), SUB_PCT (second line, default 3.5), CRF (default 18).
set -euo pipefail

if [[ $# -lt 2 || ! -f "$1" || ! -f "$2" ]]; then
  echo "Usage: $0 input.mp4 subs.(srt|ass) [output.mp4]" >&2
  exit 1
fi
for t in ffmpeg ffprobe python3; do
  command -v "$t" >/dev/null || { echo "$t not found in PATH" >&2; exit 1; }
done

IN="$1"; SUBS="$2"; OUT="${3:-${IN%.*}_subbed.mp4}"
CRF="${CRF:-18}"
MAIN_PCT="${MAIN_PCT:-5.2}"
SUB_PCT="${SUB_PCT:-3.5}"

if [[ -z "${FONT_NAME:-}" ]]; then
  FONT_NAME="Arial"
  if command -v fc-list >/dev/null; then
    for cand in "Noto Sans CJK SC" "Source Han Sans SC" "PingFang SC" "Microsoft YaHei" "WenQuanYi Zen Hei" "DejaVu Sans"; do
      if fc-list | grep -qi "$cand"; then FONT_NAME="$cand"; break; fi
    done
  fi
fi

W=$(ffprobe -v error -select_streams v:0 -show_entries stream=width -of csv=p=0 "$IN")
H=$(ffprobe -v error -select_streams v:0 -show_entries stream=height -of csv=p=0 "$IN")

TMP=$(mktemp -d); trap 'rm -rf "$TMP"' EXIT
ext="${SUBS##*.}"; ext="$(echo "$ext" | tr 'A-Z' 'a-z')"

if [[ "$ext" == "ass" ]]; then
  ASS="$TMP/subs.ass"; cp "$SUBS" "$ASS"
else
  ASS="$TMP/subs.ass"
  python3 - "$SUBS" "$ASS" "$W" "$H" "$FONT_NAME" "$MAIN_PCT" "$SUB_PCT" <<'PY'
import re, sys
src, dst, W, H, font, main_pct, sub_pct = sys.argv[1:8]
W, H = int(W), int(H)
main_fs = round(H * float(main_pct) / 100)
sub_fs = round(H * float(sub_pct) / 100)
# Vertical videos need a larger bottom margin to clear the platform UI.
margin_v = round(H * (0.20 if H > W else 0.07))
margin_lr = round(W * 0.06)
text = open(src, encoding="utf-8-sig").read().replace("\r\n", "\n")

def ts(t):
    h, m, rest = t.strip().split(":")
    s, ms = rest.replace(",", ".").split(".")
    return "%d:%02d:%02d.%02d" % (int(h), int(m), int(s), int(ms[:2].ljust(2, "0")))

out = [
    "[Script Info]", "ScriptType: v4.00+", "PlayResX: %d" % W, "PlayResY: %d" % H, "WrapStyle: 0", "",
    "[V4+ Styles]",
    "Format: Name,Fontname,Fontsize,PrimaryColour,SecondaryColour,OutlineColour,BackColour,Bold,Italic,Underline,StrikeOut,ScaleX,ScaleY,Spacing,Angle,BorderStyle,Outline,Shadow,Alignment,MarginL,MarginR,MarginV,Encoding",
    # BorderStyle 3 = opaque box; &H99000000 = black at ~60% opacity
    "Style: Default,%s,%d,&H00FFFFFF,&H00FFFFFF,&H99000000,&H99000000,-1,0,0,0,100,100,0,0,3,%d,0,2,%d,%d,%d,1"
    % (font, main_fs, max(6, round(H * 0.008)), margin_lr, margin_lr, margin_v),
    "", "[Events]", "Format: Layer,Start,End,Style,Name,MarginL,MarginR,MarginV,Effect,Text",
]
for block in re.split(r"\n\s*\n", text.strip()):
    lines = [l for l in block.split("\n") if l.strip()]
    if len(lines) < 2:
        continue
    i = 1 if "-->" in lines[1] else 0
    if "-->" not in lines[i]:
        continue
    a, b = [x.strip() for x in lines[i].split("-->")]
    body = lines[i + 1:]
    if not body:
        continue
    txt = body[0]
    if len(body) > 1:
        txt += "\\N{\\fs%d}" % sub_fs + " ".join(body[1:])
    out.append("Dialogue: 0,%s,%s,Default,,0,0,0,,%s" % (ts(a.split()[0]), ts(b.split()[0]), txt))
open(dst, "w", encoding="utf-8").write("\n".join(out) + "\n")
PY
fi

# Run inside TMP so the filter path needs no escaping.
cp "$ASS" "$TMP/s.ass"
ABS_IN="$(cd "$(dirname "$IN")" && pwd)/$(basename "$IN")"
case "$OUT" in /*) ABS_OUT="$OUT" ;; *) ABS_OUT="$(pwd)/$OUT" ;; esac
( cd "$TMP" && ffmpeg -hide_banner -loglevel error -y -i "$ABS_IN" -vf "ass=s.ass" \
    -c:v libx264 -preset medium -crf "$CRF" -pix_fmt yuv420p -c:a copy -movflags +faststart "$ABS_OUT" )
echo "Wrote $OUT (font: $FONT_NAME, ${W}x${H})"
