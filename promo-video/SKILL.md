---
name: promo-video
description: Make animated vertical promo videos (Instagram/TikTok Reels, Stories, WhatsApp status, paid social ads) for any app or product from a short brief. Produces a 1080x1920 MP4 with a neural voiceover, motion graphics in the product's brand style, real screen recordings on a 3D laptop or phone, karaoke captions, and original synthesized music and SFX. Use whenever the user asks for a promo, reel, ad, teaser, launch or campaign video for one of their apps, wants a new cut or shorter edit of an earlier one, or describes a campaign idea and expects a video, even if they only say "make me a video".
---

# Promo videos

Short vertical videos for whatever product the current repo is. The pipeline is plain Python: scene functions
draw each frame with PIL/OpenCV, edge-tts gives the voice and word timestamps, numpy synthesizes all audio, and
ffmpeg encodes. Anything you can draw you can animate. If the repo already has a product-specific video skill,
use that one instead.

## The bar

Read `references/quality-bar.md` and look at `references/gallery/*.jpg` before every new video. A clean video that
looks like animated slides has failed.

## Brand kit (per product)

Everything product-specific lives in the app's repo, in `video-brand/`: `brand.json` (colours, fonts, logo,
voice, language, CTA, footage folder) and `guide.md` (audience, tone, allowed claims, pronunciations, footage
moments). Format: `references/brand-kit.md`. If it's missing, draft it from the repo (design tokens, logo,
landing page copy), show the user the claims and voice you picked, and only then make the video. Read
`guide.md` before every video.

## Ground rules

- **TTS is an external service.** edge-tts sends the script text to Microsoft. Get the user's OK once per
  product (`"tts_approved": true` in brand.json records it) and send nothing but the ad script.
- **Claims come from the product's own landing page or docs.** No "free", prices, user counts or rankings
  unless the user confirms them. Mock numbers on screen are fine; say they're illustrative.
- **Use the official logo file**; never redraw it.
- **Don't imitate real people or apps.** Invented names, generic message cards.
- Work files go in the session scratchpad; finished videos go to `~/Downloads`.

## Workflow

`SK` = this skill's directory, `B` = the app repo's `video-brand/`, `W` = a new work dir in the scratchpad.
Setup and TTS need the network; `check.py` downloads Whisper weights on first run.

### 0. Setup

```bash
$SK/scripts/setup.sh                  # venv at ~/.cache/promo-video/venv
$SK/scripts/new.sh $W $B              # starter: script.json, scenes.py (3 scenes), audio.py
# $SK/scripts/new.sh $W $B campaign-45s   # or start from a reference video (also: stories-18s)
cd $W                                 # run everything from here, through $SK/scripts/mvpy
```

### 1. Concept

Read `references/creative-playbook.md`. Settle the audience, the one action the viewer should take, the length
(default 30-45 s; Stories 15-20 s), a hook for the first 1.5 s, one visual idea per voice line, and the CTA.
Ask one question only if the audience or goal is unclear; otherwise decide and mention your choices.

### 2. Script and voice

Write `script.json` (one key per line: `p1`, `p2`, ...). Read `references/voice-and-copy.md` first.

```bash
$SK/scripts/mvpy $SK/scripts/vo.py              # vo/*.wav, vo/words.json, prints word times and a suggested PL
$SK/scripts/mvpy $SK/scripts/check.py vo/*.wav  # Whisper read-back: catch garbled words before rendering
```

Regenerate a single line with `vo.py p3`. To preview visuals before TTS, `standin.py` writes a silent voice with
estimated word timings.

### 3. Timeline

In `scenes.py`, set `PL` (line starts) and `SCN` (scene starts) from the printed plan, adding 0.3-0.6 s of air
before reveals and about 1 s for the logo. Scenes start about 0.1 s before their line. Time every visual with
`GW(line, word)` / `LW(scene, line, word)` so re-recorded lines re-time themselves.

### 4. Scenes

One `sc_<name>(t)` per scene returning an RGB array, then `FN`, `TRANS`, captions and `render_t`. API:
`references/api.md`. Two rules: caches must not depend on frame order (`full` renders in parallel chunks), and
the fonts have no ✓ ★ or emoji (use `pill(icon="check")`, `toast()`, `check_mark()` or `patch()`).

Product footage beats illustration. Cut screen recordings into frames:

```bash
$SK/scripts/mvpy $SK/scripts/clips.py dash dashboard.mp4 6.6 3.6            # 1728x1080, for laptop()
$SK/scripts/mvpy $SK/scripts/clips.py --phone book booking-mobile.mp4 0 3   # 600x1140, for phone_body()
```

**Look at your frames.** `$SK/scripts/mvpy scenes.py stills 0.8 2.4 5.9` writes `out/sheet.png`; read it. Fix
text overflow, overlaps, empty frames, clip-art looks, captions (y≈1495) covering UI, and safe zones (Reels:
no text above y 180 or below 1700; Stories: keep it between 250 and 1650). This step decides the quality: run the critique pass and checklist in `references/quality-bar.md`.

### 5. Sound

`audio.py` places the voice, pins an SFX to every on-screen event and builds a music arc with `mvlib.sfx`.
`levels(tl=S.TL)` should show music at least 10 dB under the voice on every line.

### 6. Render and deliver

```bash
$SK/scripts/mvpy audio.py
$SK/scripts/mvpy scenes.py full cap
$SK/scripts/mvpy $SK/scripts/deliver.py <topic>          # ~/Downloads/<brand>-<topic>.mp4
```

For editing flexibility, also render `CAPTIONS=0 $SK/scripts/mvpy scenes.py full clean` and pass `--all` to
`deliver.py` for the four caption/music variants. Check the contact sheet and transcript it prints (target
-14 LUFS), then report: the scenes, the final script, and every caveat (mock numbers, invented names, claims
to confirm, assumed URLs). Offer tweaks and a social caption.
