"""Silent stand-in voice, to preview a video's visuals without calling TTS: writes vo/*.wav and vo/words.json.

    cd <work> && mvpy <skill>/scripts/standin.py

Word timings are spread evenly inside each line's slot, taken from PL in scenes.py. Run vo.py for the real voice
(it overwrites both), then retime PL/SCN from its output.
"""
import ast, json, os, re, wave
from mvlib.core import WORK

os.makedirs(os.path.join(WORK, "vo"), exist_ok=True)
lines = json.load(open(os.path.join(WORK, "script.json")))["lines"]
src = open(os.path.join(WORK, "scenes.py")).read()
PL = ast.literal_eval(re.search(r"^PL = (\{.*?\})", src, re.S | re.M).group(1))
starts = sorted(PL.values())
out = {}
for key, txt in lines.items():
    words = re.findall(r"[\w']+", txt)
    later = [s for s in starts if s > PL[key]]
    slot = (later[0] - PL[key] - 0.1) if later else 0.34 * len(words)
    step = min(0.34, slot / len(words))
    out[key] = [(w, round(i * step, 3), round((i + 0.9) * step, 3)) for i, w in enumerate(words)]
    with wave.open(os.path.join(WORK, f"vo/{key}.wav"), "wb") as f:
        f.setnchannels(1); f.setsampwidth(2); f.setframerate(48000)
        f.writeframes(b"\0\0" * int(48000 * len(words) * step))
json.dump(out, open(os.path.join(WORK, "vo/words.json"), "w"), ensure_ascii=False)
print(f"stand-in voice for {len(out)} lines")
