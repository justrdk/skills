"""Voice-driven timeline: line placements, word timestamps, scene starts.

Everything on screen is timed from the voiceover. vo/words.json (written by scripts/vo.py) holds, per line key,
a list of [word, start, end] in seconds relative to the line's own audio. PL places each line on the global
timeline; GW/GE give the global start/end of word i of line p, LW the same relative to a scene's start.
"""
import json, os, unicodedata
from .core import WORK


def _norm(s):
    s = unicodedata.normalize("NFD", s.lower())
    return "".join(c for c in s if c.isalnum())


class Timeline:
    def __init__(self, placements, scenes, end=None, words_path=None, end_pad=1.8):
        """end=None -> last spoken word + end_pad (time to read the final URL/CTA)."""
        self.VW = json.load(open(words_path or os.path.join(WORK, "vo/words.json")))
        self.PL = dict(placements)
        self.SCN = list(scenes)
        missing = [p for p in self.PL if p not in self.VW]
        if missing:
            raise KeyError(f"lines placed but not in words.json: {missing} (run scripts/vo.py)")
        self.END = float(end) if end is not None else round(max(self.line_end(p) for p in self.PL) + end_pad, 2)
        self.ST = {n: s for n, s in self.SCN}
        self.NX = {self.SCN[k][0]: (self.SCN[k + 1][1] if k + 1 < len(self.SCN) else self.END) for k in range(len(self.SCN))}

    def idx(self, p, i):
        """i may be an int index or a word (accent/case-insensitive, first match; 'word#2' for the 2nd match)."""
        if isinstance(i, int):
            return i
        w, _, nth = i.partition("#")
        nth = int(nth or 1); key = _norm(w)
        for k, (txt, *_r) in enumerate(self.VW[p]):
            if _norm(txt) == key:
                nth -= 1
                if nth == 0:
                    return k
        raise KeyError(f"word {i!r} not in line {p}: {[x[0] for x in self.VW[p]]}")

    def GW(self, p, i):
        return self.PL[p] + self.VW[p][self.idx(p, i)][1]

    def GE(self, p, i):
        return self.PL[p] + self.VW[p][self.idx(p, i)][2]

    def LW(self, scene, p, i):
        return self.GW(p, i) - self.ST[scene]

    def line_end(self, p):
        return self.PL[p] + self.VW[p][-1][2]

    def scene_at(self, t):
        return [n for n, s in self.SCN if s <= t][-1]

    def dump(self):
        for p in self.PL:
            ws = " ".join(f"{w}@{self.GW(p, k):.2f}" for k, (w, *_r) in enumerate(self.VW[p]))
            print(f"{p:>4} {self.PL[p]:6.2f}-{self.line_end(p):6.2f}  {ws}")
