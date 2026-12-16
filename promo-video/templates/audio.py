"""Soundtrack (starter template): voice + an SFX on every visual event + a music arc, all pinned to the timeline.

    mvpy audio.py   -> out/audio_music.wav, out/audio_nomusic.wav, levels per voice line
"""
import numpy as np
import scenes as S
from mvlib.sfx import *

END = S.END
N = int(END * SR)
GW, LW, ST = S.GW, S.LW, S.ST


def music():
    out = np.zeros(N + 4 * SR, np.float32)
    t_drop = GW("p2", -1)
    tension(out, 0, t_drop)                             # anxious bed under the hook
    add(out, s_riser(1.0) * 0.16, t_drop - 1.0)         # build into the drop
    groove(out, t_drop, END - 1.6, bpm=104)             # change key/tempo/progression per video
    final_chord(out, END - 1.6)
    return fade_tail(out[:N], END)


def main():
    vo = place_vo(S.TL, N)
    fx = np.zeros(N, np.float32)
    for k in range(len(S.TL.VW["p1"])):                 # each hook word pops
        add(fx, s_pop(600 + 120 * k), GW("p1", k) - 0.05, 0.2)
    add(fx, s_whoosh(0.5, 300, 4000), ST["logo"] - 0.3, 0.15)
    tb = GW("p2", -1)
    add(fx, s_impact(1.4), tb - 0.03, 0.3)
    add(fx, s_shimmer(1568, 8, 0.04), tb, 0.4)
    add(fx, s_whoosh(), ST["cta"] - 0.3, 0.14)
    add(fx, s_pop(900), GW("p3", -1) - 0.35, 0.22)
    tap = S.TL.line_end("p3") + 0.3
    add(fx, s_tap(), tap, 0.45)
    add(fx, s_ding((1568, 1976, 2349), 0.1, 1.4), tap + 0.05, 0.24)
    write_mixes(vo, fx, music())
    levels(tl=S.TL)


if __name__ == "__main__":
    main()
