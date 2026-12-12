---
name: ai-video-skill
description: Turn a one-line idea into a finished cinematic short video (15/30/60s, 16:9 or 9:16). Use when asked to make, script, render, subtitle or quality-check a short video, trailer, explainer or social clip. Covers storyboard, a pure-code 3D track (Blender/Remotion/Three.js), an AI video-generation track plus FFmpeg post-production, bilingual burned-in subtitles, and a mandatory automated QA gate.
---

# AI Video Skill

Pipeline: **Storyboard -> Render (code-3d | ai-gen | hybrid) -> QA gate**. Never skip Stage 3.
Requires: Python 3, ffmpeg + ffprobe. Optional: Blender 3.6+, Node 18+ (Remotion / Three.js), an AI video-generation tool.

Work in a scratch folder (for example `video-work/`). Keep every intermediate file so a failed shot can be re-rendered alone.

## Stage 1 - Storyboard & shot list

1. Clarify only what you must: topic, duration (15/30/60), aspect, language(s), and any people or brands that appear. If unspecified, default to 30s, 16:9, Simplified Chinese main line plus small English line.
2. Generate the skeleton:

```bash
python3 scripts/storyboard_init.py --topic "<one-line idea>" --duration 30 --aspect 16:9 --mode hybrid --out work/board.json
```

   Modes: `code-3d` (all shots rendered with code), `ai-gen` (all shots from a video model), `hybrid` (alternating; code shots for objects/graphics, AI shots for people and organic scenes).
3. Fill in every `TODO` in the JSON/MD: visual, prompt or code asset, narration, subtitles, sound cue.

**Pacing rules**

| Length | Shots | Rules |
|--------|-------|-------|
| 15s | 4 | Hook within 2s. One idea per shot (3-4s). Hard cut to end card. |
| 30s | 7 | Hook within 2.5s. Act 1 setup (0-8s), Act 2 build (8-22s), Act 3 payoff (22-30s). |
| 60s | 12 | Hook within 3s. Four chapters of about 3 shots. A pattern break (new angle, scale or sound) every ~15s. |

**Framing rules**

- 16:9 (1920x1080): cinematic widescreen; keep titles inside the central 90%.
- 9:16 (1080x1920): keep subtitles and titles out of the top 12% and bottom 20% (platform UI). Favor close-ups; wide shots lose detail on phones.
- Vary shot size and camera move shot to shot; never repeat the same framing twice in a row.
- Every person or brand named in the narration should appear on screen (licensed or user-supplied image). Do not invent likenesses of real people with AI generation.

## Stage 2A - Pure-code 3D / motion track

Use for logos, products, vehicles, rockets, UI, data, abstract scenes. Fully deterministic and re-renderable.

**Blender (headless)**

```bash
blender --background --python templates/blender_cinematic_starter.py -- \
  --out work/s01_ --duration 5 --fps 30 --aspect 16:9 --engine eevee
ffmpeg -framerate 30 -i work/s01_%04d.png -c:v libx264 -crf 18 -pix_fmt yuv420p work/s01.mp4
```

- The template gives a dark studio, 3-point lighting (key/fill/rim), volumetric haze, depth of field, and a slow eased orbit plus dolly-in. Replace `build_subject()` with your own model (`bpy.ops.import_scene.gltf` etc.).
- Test with `--samples 16` and a short `--duration` first; do the final render at 64+ (EEVEE) or 128+ (Cycles).
- Cinematic rules: one key light direction per shot, a rim light to separate subject from background, small orbit arcs (30-90 degrees), slow moves (a 5s shot should travel less than 20% of the subject distance), shallow depth of field (f/2.8).
- Blender 4.2+ names the engine `BLENDER_EEVEE_NEXT`; the template handles both.

**Remotion / Three.js** (alternative for typography, UI and data animations): build one composition per shot at the storyboard resolution and 30fps, render with `npx remotion render <comp> out/sNN.mp4`, and keep text inside the safe margins from the storyboard.

## Stage 2B - AI video generation + post-production

Use for people, faces, organic motion, real-world scenes.

**Prompt discipline** (one prompt per shot, 3-6 seconds each; short clips drift less)

1. Structure: `subject + action + setting + lighting + lens/camera + style + constraints`.
2. Be concrete and physical: "35mm, shallow depth of field, golden-hour backlight, slow push-in" beats "beautiful cinematic".
3. One action per shot. Multi-step actions produce morphing.
4. Realistic faces: specify age range, skin texture ("natural pores, subtle imperfections"), a single consistent light source, and eye line. Avoid extreme close-ups of hands, teeth and text.
5. Keep a "character sheet" string (clothing, hair, palette) and paste it verbatim into every shot that features the subject.
6. Never request readable text inside the generated image; add titles and subtitles in post.
7. Use image-to-video from a good still when the tool supports it; it locks identity and composition.

**Known artifacts to reject and re-roll**: warped hands/fingers, melting or doubled text, face drift between frames, limbs that pass through objects, flickering backgrounds, audio that does not match the on-screen action (for example footsteps with no feet), and unreadable gibberish on screens or labels.

**Assemble**

```bash
# normalise every clip first, then concat
for f in work/clips/*.mp4; do
  ffmpeg -y -i "$f" -vf "scale=1920:1080:force_original_aspect_ratio=decrease,pad=1920:1080:(ow-iw)/2:(oh-ih)/2,fps=30,format=yuv420p" \
    -c:v libx264 -crf 18 -an "work/norm_$(basename "$f")"
done
printf "file '%s'\n" work/norm_*.mp4 > work/list.txt
ffmpeg -y -f concat -safe 0 -i work/list.txt -c copy work/picture.mp4
# add music / voice-over (loudness-normalised to -14 LUFS)
ffmpeg -y -i work/picture.mp4 -i work/audio.wav -filter_complex "[1:a]loudnorm=I=-14:TP=-1.5:LRA=11[a]" \
  -map 0:v -map "[a]" -c:v copy -c:a aac -b:a 192k -shortest work/with_audio.mp4
```

(For 9:16, swap the scale/pad numbers for 1080:1920.)

**Burn bilingual subtitles**

Write an SRT whose cues have the main language on line 1 and the small second language on line 2:

```
1
00:00:00,000 --> 00:00:02,500
这是第一句主字幕
This is the first English line
```

```bash
scripts/burn_bilingual_subs.sh work/with_audio.mp4 work/subs.srt work/final.mp4
```

The script converts the SRT to a styled ASS (large main line, smaller second line, dark semi-transparent box, larger bottom margin for vertical video) and burns it in. Keep main lines at 14 characters or fewer and English at 42 characters or fewer per line. Pass your own `.ass` to override styling.

## Stage 3 - Mandatory QA gate

Run on every deliverable before telling the user it is done:

```bash
scripts/qa_contact_sheet.sh work/final.mp4 work/final_contact.jpg
```

It prints duration, resolution, fps, video codec, audio codec/sample rate/channels, A/V duration drift and a `volumedetect` summary, and writes a 3x3 timestamped contact sheet. Exit code 2 means warnings.

**You must then open the contact sheet image and inspect it.** Pass criteria:

- [ ] Duration within +-0.5s of the target; resolution and aspect match the storyboard.
- [ ] An audio stream exists (unless silent was requested), mean volume between about -30 dB and -8 dB, no clipping, A/V drift under 0.5s.
- [ ] No garbled text, warped faces or hands, flicker, black frames or stretched aspect in any of the 9 frames.
- [ ] Subtitles are readable and inside the safe margins; every named person/brand is shown.
- [ ] The first 2-3 seconds contain the hook.

If anything fails, fix only the offending shot (the storyboard IDs map to files), re-assemble, and re-run the gate. Deliver the mp4 plus the storyboard and note anything you could not verify (for example "audio not checked by ear").

## Delivery notes

- Export H.264 + AAC, yuv420p, `-movflags +faststart`, under the target platform's size limit (X: 512 MB / 2:20 max; keep social clips under 50 MB where possible).
- Avoid sensitive or suggestive content: it is limited by social platforms and hurts reach.
- State plainly what was generated by AI vs. rendered by code if asked; do not pass AI footage off as real documentary footage.
