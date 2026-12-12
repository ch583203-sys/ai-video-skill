#!/usr/bin/env python3
"""storyboard_init.py - generate a structured shot-list skeleton for a short video.

Zero external dependencies (Python 3.8+).

Example:
    python3 scripts/storyboard_init.py --topic "X, Grok Bot, SpaceX, Tesla" \
        --duration 30 --aspect 16:9 --mode hybrid --out board.json

Writes <out>.json (machine-readable) and a sibling .md (human-readable).
The agent is expected to replace every "TODO" field before rendering.
"""
import argparse
import json
import os
import sys

# Pacing rules per total duration.
PACING = {
    15: {"shots": 4, "note": "Hook in <=2s, one idea per shot (~3-4s each), hard cut to the end card."},
    30: {"shots": 7, "note": "Hook <=2.5s, 3-act arc (setup / build / payoff), ~4s average shot."},
    60: {"shots": 12, "note": "Hook <=3s, 4 chapters of ~3 shots, a pattern break every ~15s."},
}

FRAMING = {
    "16:9": {"resolution": "1920x1080", "safe_margin_pct": 5,
             "note": "Cinematic widescreen. Keep titles inside the central 90%."},
    "9:16": {"resolution": "1080x1920", "safe_margin_pct": 10,
             "note": "Vertical mobile. Keep subtitles/titles out of the top 12% and bottom 20% (UI overlays)."},
}

SHOT_CYCLE = ["wide establishing", "medium", "close-up", "insert / detail",
              "tracking / dolly", "low-angle hero", "over-the-shoulder", "macro"]
CAMERA_CYCLE = ["slow dolly-in", "orbit 30 deg", "static locked-off", "handheld drift",
                "crane up", "push-in", "pan right", "pull-back reveal"]


def build_storyboard(topic, duration, aspect, mode):
    pace = PACING[duration]
    n = pace["shots"]
    per_shot = duration / float(n)
    shots = []
    for i in range(n):
        start = round(per_shot * i, 2)
        end = round(per_shot * (i + 1), 2) if i < n - 1 else float(duration)
        if i == 0:
            role = "HOOK"
        elif i == n - 1:
            role = "PAYOFF / END CARD"
        elif i < n // 2:
            role = "SETUP / BUILD"
        else:
            role = "ESCALATION"
        track = mode if mode != "hybrid" else ("code-3d" if i % 2 == 0 else "ai-gen")
        shots.append({
            "id": "S%02d" % (i + 1),
            "start": start,
            "end": end,
            "role": role,
            "track": track,
            "shot_size": SHOT_CYCLE[i % len(SHOT_CYCLE)],
            "camera": CAMERA_CYCLE[i % len(CAMERA_CYCLE)],
            "visual": "TODO: one concrete sentence describing what is on screen",
            "ai_prompt": "TODO: full prompt (subject, action, lighting, lens, style)" if track == "ai-gen" else "",
            "code_asset": "TODO: Blender/Remotion scene or template to use" if track == "code-3d" else "",
            "narration_zh": "TODO: Simplified Chinese line (<=14 chars per subtitle line)",
            "subtitle_en": "TODO: short English line (<=42 chars per line)",
            "sfx_music": "TODO: sound design cue",
            "transition_out": "cut" if i < n - 1 else "fade to black",
        })
    return {
        "topic": topic,
        "duration_s": duration,
        "aspect": aspect,
        "resolution": FRAMING[aspect]["resolution"],
        "fps": 30,
        "mode": mode,
        "pacing_rule": pace["note"],
        "framing_rule": FRAMING[aspect]["note"],
        "safe_margin_pct": FRAMING[aspect]["safe_margin_pct"],
        "audio": {"music": "TODO", "voiceover": "TODO or none", "loudness_target_lufs": -14},
        "shots": shots,
        "qa_checklist": [
            "Run scripts/qa_contact_sheet.sh on the final mp4",
            "Duration within +-0.5s of target",
            "Audio stream present and mean volume between -30 dB and -8 dB",
            "No garbled text / warped faces / extra fingers in the contact sheet",
            "Subtitles readable on a phone-sized preview",
        ],
    }


def to_markdown(b):
    def cell(s):
        return str(s).replace("|", "/")

    lines = [
        "# Storyboard: %s" % b["topic"],
        "",
        "- Duration: **%ss** | Aspect: **%s** (%s @ %sfps) | Mode: **%s**" % (
            b["duration_s"], b["aspect"], b["resolution"], b["fps"], b["mode"]),
        "- Pacing: %s" % b["pacing_rule"],
        "- Framing: %s" % b["framing_rule"],
        "",
        "| Shot | Time | Role | Track | Size / Camera | Visual | Prompt / Asset | ZH line | EN line | Audio |",
        "|------|------|------|-------|---------------|--------|----------------|---------|---------|-------|",
    ]
    for s in b["shots"]:
        lines.append("| %s | %.1f-%.1fs | %s | %s | %s / %s | %s | %s | %s | %s | %s |" % (
            s["id"], s["start"], s["end"], s["role"], s["track"], s["shot_size"], s["camera"],
            cell(s["visual"]), cell(s["ai_prompt"] or s["code_asset"]), cell(s["narration_zh"]),
            cell(s["subtitle_en"]), cell(s["sfx_music"])))
    lines += ["", "## QA checklist", ""]
    lines += ["- [ ] " + c for c in b["qa_checklist"]]
    lines.append("")
    return "\n".join(lines)


def main(argv=None):
    p = argparse.ArgumentParser(description="Generate a short-video storyboard skeleton (JSON + Markdown).")
    p.add_argument("--topic", required=True, help="One-line idea / subject of the video")
    p.add_argument("--duration", type=int, choices=sorted(PACING), default=30, help="Seconds: 15, 30 or 60")
    p.add_argument("--aspect", choices=sorted(FRAMING), default="16:9", help="16:9 or 9:16")
    p.add_argument("--mode", choices=["code-3d", "ai-gen", "hybrid"], default="hybrid")
    p.add_argument("--out", default="storyboard.json", help="Output JSON path (a .md is written next to it)")
    a = p.parse_args(argv)

    board = build_storyboard(a.topic.strip(), a.duration, a.aspect, a.mode)
    out_dir = os.path.dirname(os.path.abspath(a.out))
    os.makedirs(out_dir, exist_ok=True)
    with open(a.out, "w", encoding="utf-8") as f:
        json.dump(board, f, ensure_ascii=False, indent=2)
        f.write("\n")
    md_path = os.path.splitext(a.out)[0] + ".md"
    with open(md_path, "w", encoding="utf-8") as f:
        f.write(to_markdown(board))
    print("Wrote %s and %s (%d shots, %ss, %s, %s)" % (
        a.out, md_path, len(board["shots"]), board["duration_s"], board["aspect"], board["mode"]))
    return 0


if __name__ == "__main__":
    sys.exit(main())
