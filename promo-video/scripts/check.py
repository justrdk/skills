"""Verify audio/video files: Whisper transcript, format, loudness (finished videos), optional contact sheet.

    mvpy <skill>/scripts/check.py vo/p3.wav vo/p10.wav          # did the voice say it right?
    mvpy <skill>/scripts/check.py --contact out/final.mp4       # + out/<name>_contact.png (grid sized to the video)

Whisper often mishears invented brand names; that alone is not a mispronunciation. Anything else garbled is:
rewrite the line (see references/voice-and-copy.md) and regenerate it.
(Deliberately does not import mvlib: OpenCV + Whisper's PyAV in one process print objc dylib warnings.)
"""
import json, math, os, re, subprocess, sys
import numpy as np
import imageio_ffmpeg

FFMPEG = imageio_ffmpeg.get_ffmpeg_exe()
WORK = os.environ.get("MV_WORK") or os.getcwd()
BRAND_DIR = os.environ.get("MV_BRAND")
if not BRAND_DIR and os.path.exists(os.path.join(WORK, ".brand")):
    BRAND_DIR = open(os.path.join(WORK, ".brand")).read().strip()
try:
    LANG = json.load(open(os.path.join(BRAND_DIR, "brand.json")))["language"][:2]
except Exception:
    LANG = None  # let Whisper detect it
args = sys.argv[1:]
contact = "--contact" in args
files = [a for a in args if a != "--contact"]
if not files:
    sys.exit(__doc__)
import logging
import ctranslate2
ctranslate2.set_log_level(logging.ERROR)  # hide the "try device=mps" tip
from faster_whisper import WhisperModel
model = WhisperModel("medium", compute_type="int8")
for f in files:
    raw = subprocess.run([FFMPEG, "-loglevel", "error", "-i", f, "-ac", "1", "-ar", "16000", "-f", "f32le", "-"],
                         capture_output=True).stdout
    a = np.frombuffer(raw, dtype=np.float32)
    dur = len(a) / 16000
    segs, _ = model.transcribe(a, language=LANG)
    print(f"\n{os.path.basename(f)} ({dur:.2f}s): " + " ".join(s.text.strip() for s in segs))
    is_video = bool(re.search(r"\.(mp4|mov)$", f, re.I))
    if not is_video:
        continue
    info = subprocess.run([FFMPEG, "-hide_banner", "-i", f], capture_output=True, text=True).stderr
    for line in info.splitlines():
        if "Stream #" in line:
            print("  " + line.strip())
    lu = subprocess.run([FFMPEG, "-hide_banner", "-nostats", "-i", f, "-af", "ebur128", "-f", "null", "-"],
                        capture_output=True, text=True).stderr
    m = re.findall(r"I:\s+(-?[\d.]+) LUFS", lu)
    if m:
        print(f"  integrated loudness: {m[-1]} LUFS (target -14)")
    if contact:
        n = 50  # about 50 cells whatever the length
        fps = n / max(dur, 1); cols = 10; rows = math.ceil(min(n, dur * fps + 1) / cols)
        outp = os.path.join(WORK, "out", os.path.splitext(os.path.basename(f))[0] + "_contact.png")
        subprocess.run([FFMPEG, "-hide_banner", "-loglevel", "error", "-y", "-i", f, "-vf",
                        f"fps={fps:.4f},scale=180:-1,tile={cols}x{rows}", "-frames:v", "1", outp], check=True)
        print(f"  contact sheet: {outp} (1 cell every {1 / fps:.2f}s)")
