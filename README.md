# ai-video-skill

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)
[![Agent Skill](https://img.shields.io/badge/Agent-Skill-blue.svg)](SKILL.md)
[![Works with](https://img.shields.io/badge/works%20with-Codex%20%7C%20Claude%20Code%20%7C%20Cursor%20%7C%20Grok%20Bot-black.svg)](#install--安装)

**English** | [简体中文](#简体中文)

An open-source **Agent Skill pack** that turns a **one-line idea into a cinematic short video** (15 / 30 / 60 s, 16:9 or 9:16). Drop it into **Codex (GPT-6.3 Astra)**, **Claude Code**, **Cursor** or **Grok Bot** and your agent follows a proven pipeline instead of improvising: storyboard, render, then a hard QA gate.

## Why

AI agents can already write the Blender script or call a video model, but most failed videos fail on the boring parts: no plan, off-pacing, garbled frames nobody looked at, missing or desynced audio, unreadable subtitles. This skill encodes those lessons as instructions plus small, dependency-free tools.

## Pipeline

```
 1-line idea
     |
     v
[1] STORYBOARD            scripts/storyboard_init.py -> shot list (JSON + Markdown)
     |                    pacing rules for 15/30/60s, 16:9 / 9:16 framing
     v
[2] DUAL-TRACK RENDER
     |-- 2A code 3D/motion   Blender (headless) / Remotion / Three.js
     |                       templates/blender_cinematic_starter.py
     |-- 2B AI video gen     prompt discipline + FFmpeg assembly
     |                       scripts/burn_bilingual_subs.sh
     v
[3] QA GATE (mandatory)   scripts/qa_contact_sheet.sh
                          3x3 timestamped contact sheet + ffprobe/volumedetect report
```

## Repository layout

| Path | What it does |
|------|--------------|
| `SKILL.md` | The skill itself (YAML frontmatter + step-by-step instructions) |
| `scripts/storyboard_init.py` | Zero-dependency storyboard generator (`--topic --duration --aspect --mode --out`) |
| `scripts/burn_bilingual_subs.sh` | Burn mobile-safe bilingual subtitles (dark semi-transparent box) |
| `scripts/qa_contact_sheet.sh` | Contact sheet + duration/resolution/fps/codec/audio/volume report |
| `templates/blender_cinematic_starter.py` | Headless Blender: dark studio, 3-point light, haze, orbiting camera, 1080p |

## Install / 安装

Requirements: Python 3, **ffmpeg** (with ffprobe). Optional: Blender 3.6+ and Node 18+.

```bash
git clone https://github.com/ch583203-sys/ai-video-skill.git
cd ai-video-skill && chmod +x scripts/*.sh scripts/*.py

# pick the folder your agent reads skills from:
mkdir -p .cursor/skills/ai-video-skill     # Cursor   (project: ./.cursor/skills, global: ~/.cursor/skills)
# mkdir -p .claude/skills/ai-video-skill   # Claude Code (project: ./.claude/skills, global: ~/.claude/skills)
# mkdir -p ~/.codex/skills/ai-video-skill  # Codex (your Codex skills folder)

cp -r SKILL.md scripts templates .cursor/skills/ai-video-skill/
```

Grok Bot: attach or paste `SKILL.md` and keep `scripts/` and `templates/` in the working folder.

## Usage

Just ask your agent:

> "Use the ai-video-skill to make a 30-second 16:9 cinematic video introducing X, Grok Bot, SpaceX and Tesla, Chinese subtitles with small English underneath."

Or run the tools directly:

```bash
# 1) plan
python3 scripts/storyboard_init.py --topic "X, Grok Bot, SpaceX, Tesla" \
  --duration 30 --aspect 16:9 --mode hybrid --out work/board.json

# 2A) code-3d shot (headless Blender) then encode
blender --background --python templates/blender_cinematic_starter.py -- --out work/s01_ --duration 5
ffmpeg -framerate 30 -i work/s01_%04d.png -c:v libx264 -crf 18 -pix_fmt yuv420p work/s01.mp4

# 2B) burn subtitles (SRT line 1 = Chinese, line 2 = English)
scripts/burn_bilingual_subs.sh work/with_audio.mp4 work/subs.srt work/final.mp4

# 3) QA gate
scripts/qa_contact_sheet.sh work/final.mp4 work/final_contact.jpg
```

Example QA output:

```
=== QA REPORT: work/final.mp4 ===
Duration   : 30.04s
Resolution : 1920x1080
FPS        : 30.00
Video codec: h264
Audio codec: aac | 48000 Hz | 2 ch
A/V drift  : 0.02s
Volume     : mean -17.8 dB | max -2.1 dB
Contact sheet: work/final_contact.jpg
RESULT: PASS
```

## Notes

- Do not generate AI likenesses of real people without permission; show licensed or user-supplied photos for anyone named in a video.
- Disclose AI-generated footage where platforms or context require it.

## Author & License

Created by [@Eason__08](https://x.com/Eason__08). Released under the [MIT License](LICENSE). Issues and PRs welcome.

---

## 简体中文

一个开源的 **Agent Skill 工具包**：让 AI 智能体把**一句话创意**做成**电影感短视频**（15 / 30 / 60 秒，16:9 或 9:16）。支持 **Codex（GPT-6.3 Astra）**、**Claude Code**、**Cursor**、**Grok Bot**。

### 为什么做这个

让 AI 写 Blender 脚本、调用视频模型都不难，真正翻车的是这些细节：没有分镜、节奏拖沓、画面崩坏没人检查、音轨缺失或错位、字幕看不清。这个 Skill 把这些经验写成指令，再配上几个零依赖的小工具。

### 三段式流程

1. **分镜（Storyboard）**：`storyboard_init.py` 按 15/30/60 秒节奏规则和画幅生成镜头表（JSON + Markdown）。
2. **双轨渲染（Dual-Track Render）**
   - **2A 纯代码 3D / 动态**：Blender 无头渲染（`blender_cinematic_starter.py`：暗色影棚、三点布光、体积雾、环绕运镜、1080p），或 Remotion / Three.js。
   - **2B AI 视频生成 + 后期**：提示词规范（真实人脸、避免穿帮）、FFmpeg 拼接、`burn_bilingual_subs.sh` 烧录中英双语字幕（深色半透明底，手机可读）。
3. **自动质检（QA Gate，必须执行）**：`qa_contact_sheet.sh` 生成 3x3 带时间戳的联系表，并输出时长、分辨率、帧率、编码、音频采样率和音量（volumedetect）报告，提前发现音画不同步、花屏、无声。

### 安装

需要 Python 3 和 **ffmpeg**（含 ffprobe），可选 Blender 3.6+、Node 18+。

```bash
git clone https://github.com/ch583203-sys/ai-video-skill.git
cd ai-video-skill && chmod +x scripts/*.sh scripts/*.py
mkdir -p .cursor/skills/ai-video-skill      # Claude Code 用 .claude/skills，Codex 用你的 Codex skills 目录
cp -r SKILL.md scripts templates .cursor/skills/ai-video-skill/
```

### 使用

直接对智能体说：

> "用 ai-video-skill 做一支 30 秒、16:9 的电影感短片，介绍 X、Grok Bot、SpaceX 和 Tesla，中文主字幕加小号英文字幕。"

### 作者与许可证

作者：[@Eason__08](https://x.com/Eason__08)。基于 [MIT 许可证](LICENSE) 开源，欢迎提 Issue 和 PR。
