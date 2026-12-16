"""Mux the video with its audio, copy it to ~/Downloads, then verify it.

    mvpy <skill>/scripts/deliver.py <topic>          -> <brand>-<topic>.mp4 (captions + music)
    mvpy <skill>/scripts/deliver.py <topic> --all    -> 4 variants: {captions|clean}-{music|nomusic}

Needs out/cap_noaudio.mp4 (scenes.py full cap) and out/audio_music.wav (audio.py). --all also needs
out/clean_noaudio.mp4 (CAPTIONS=0 scenes.py full clean) and out/audio_nomusic.wav.
"""
import os, re, shutil, subprocess, sys
from mvlib.core import WORK, BRAND
from mvlib.render import mux

args = [a for a in sys.argv[1:] if a != "--all"]
every = "--all" in sys.argv
if len(args) != 1:
    sys.exit(__doc__)
slug = lambda s: re.sub(r"[^\w]+", "-", s.strip().lower()).strip("-")
base = os.path.join(os.path.expanduser("~/Downloads"), f"{slug(BRAND['name'])}-{slug(args[0])}")
jobs = [("cap", "music", f"{base}.mp4")]
if every:
    jobs = [(v, m, f"{base}-{vn}-{m}.mp4") for v, vn in (("cap", "captions"), ("clean", "clean")) for m in ("music", "nomusic")]
done = []
for v, m, dest in jobs:
    src_v = os.path.join(WORK, f"out/{v}_noaudio.mp4"); src_a = os.path.join(WORK, f"out/audio_{m}.wav")
    if not (os.path.exists(src_v) and os.path.exists(src_a)):
        sys.exit(f"missing {src_v} or {src_a}")
    shutil.copyfile(mux(src_v, src_a, os.path.join(WORK, f"out/{v}_{m}.mp4")), dest)
    done.append(dest)
    print(dest, flush=True)
print("\nverifying:", flush=True)
subprocess.run([sys.executable, os.path.join(os.path.dirname(os.path.abspath(__file__)), "check.py"), "--contact", done[0]])
