"""Voiceover: script.json -> vo/<key>.mp3 + .wav (48 kHz mono) + vo/words.json (word timestamps).

    mvpy <skill>/scripts/vo.py            # all lines
    mvpy <skill>/scripts/vo.py p3 p10     # regenerate only these lines (others keep their timings)
    mvpy <skill>/scripts/vo.py --plan     # no TTS: just reprint word times and the suggested PL

script.json: {"gap": 0.35, (optional "voice"/"rate" override the brand kit)
              "lines": {"p1": "Still doing this... by hand?", "p2": "...", ...}}
Line text is sent to Microsoft's online TTS (only with the user's approval; send nothing else).
Prints each line's length and a suggested back-to-back placement (PL) to paste into scenes.py.
"""
import asyncio, json, os, subprocess, sys
import numpy as np
import edge_tts
from mvlib.core import WORK, FFMPEG, BRAND

cfg = json.load(open(os.path.join(WORK, "script.json")))
LINES = cfg["lines"]
_v = BRAND.get("voice", {})
VOICE = cfg.get("voice") or _v.get("name", "en-US-AriaNeural"); RATE = cfg.get("rate") or _v.get("rate", "+5%"); GAP = cfg.get("gap", 0.35)
only = [] if "--plan" in sys.argv else (sys.argv[1:] or list(LINES))
os.makedirs(os.path.join(WORK, "vo"), exist_ok=True)


async def one(k, txt):
    c = edge_tts.Communicate(txt, VOICE, rate=RATE, boundary="WordBoundary")
    ws = []
    mp3 = os.path.join(WORK, f"vo/{k}.mp3")
    with open(mp3, "wb") as f:
        async for ch in c.stream():
            if ch["type"] == "audio":
                f.write(ch["data"])
            elif ch["type"] == "WordBoundary":
                ws.append((ch["text"], round(ch["offset"] / 1e7, 3), round((ch["offset"] + ch["duration"]) / 1e7, 3)))
    subprocess.run([FFMPEG, "-hide_banner", "-loglevel", "error", "-y", "-i", mp3, "-ar", "48000", "-ac", "1",
                    os.path.join(WORK, f"vo/{k}.wav")], check=True)
    return ws


async def main():
    wp = os.path.join(WORK, "vo/words.json")
    out = json.load(open(wp)) if os.path.exists(wp) else {}
    for k in only:
        out[k] = await one(k, LINES[k])
    json.dump(out, open(wp, "w"), ensure_ascii=False)
    t = 0.0; pl = {}
    for k in LINES:
        if k not in out:
            continue
        raw = subprocess.run([FFMPEG, "-loglevel", "error", "-i", os.path.join(WORK, f"vo/{k}.wav"), "-f", "f32le", "-"],
                             capture_output=True).stdout
        a = np.frombuffer(raw, np.float32); nz = np.where(np.abs(a) > 0.01)[0]
        s0, s1 = (nz[0] / 48000, nz[-1] / 48000) if len(nz) else (0, 0)
        pl[k] = round(t, 2)
        print(f"{k:>4} speech {s0:.2f}-{s1:.2f}s  | " + " ".join(f"{w}@{b:.2f}" for w, b, _e in out[k]))
        t += s1 + GAP
    print(f"\nback-to-back PL (gap {GAP}s, total ~{t:.1f}s):\nPL = {json.dumps(pl)}")


asyncio.run(main())
