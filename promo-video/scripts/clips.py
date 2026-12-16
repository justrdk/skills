"""Cut product footage into frame folders for clip_frame(): assets/clips/<name>/0001.jpg ... at 30 fps.

    mvpy <skill>/scripts/clips.py [--phone] <name> <source> <start_s> <dur_s> [<name> <src> <start> <dur> ...]

<source> is a video path, or a file name (extension optional) inside the brand kit's "footage" folder.
Default frames are 1728x1080 (the laptop() screen). --phone makes 600x1140 frames for phone_body(screen=...).
Other aspect ratios are fitted and padded with black. Frame index = seconds into the cut * 30.
"""
import os, subprocess, sys
from mvlib.core import WORK, FFMPEG, BRAND, brand_path

args = sys.argv[1:]
phone = "--phone" in args
args = [a for a in args if a != "--phone"]
if not args or len(args) % 4:
    sys.exit(__doc__)
W, H = (600, 1140) if phone else (1728, 1080)
for k in range(0, len(args), 4):
    name, src, ss, dur = args[k:k + 4]
    if not os.path.exists(src):
        folder = brand_path(BRAND.get("footage", "footage"))
        hits = [p for p in (os.path.join(folder, src + e) for e in ("", ".mp4", ".mov", ".webm")) if os.path.isfile(p)]
        if not hits:
            sys.exit(f"no footage {src!r} here or in {folder}")
        src = hits[0]
    d = os.path.join(WORK, "assets/clips", name)
    os.makedirs(d, exist_ok=True)
    for f in os.listdir(d):
        os.remove(os.path.join(d, f))
    subprocess.run([FFMPEG, "-hide_banner", "-loglevel", "error", "-y", "-ss", ss, "-t", dur, "-i", src, "-vf",
                    f"fps=30,scale={W}:{H}:force_original_aspect_ratio=decrease,pad={W}:{H}:(ow-iw)/2:(oh-ih)/2",
                    "-q:v", "2", os.path.join(d, "%04d.jpg")], check=True)
    print(name, len(os.listdir(d)), "frames")
