"""Doctor campaign soundtrack: Karla VO + designed SFX + music (tension -> drop -> breakdown -> outro).

Every SFX is pinned to a word (GW) or scene start (ST) from scenes.py, so re-timing the voice re-times the sound.
Run from the work dir: mvpy audio.py  ->  out/audio_music.wav, out/audio_nomusic.wav
"""
import numpy as np
import scenes as S
from mvlib.sfx import *
from mvlib import sfx

END = S.END
N = int(END * SR)
GW, GE, ST = S.GW, S.GE, S.ST


# ---------------------------------------------------------------- music
def music():
    out = np.zeros(N + 4 * SR, np.float32)
    t_fill = ST["fill"]; t_drop = GW("p4", 2); t_brk = ST["brand"]; t_cta = ST["cta"]
    # hook: anxious Bm drone + pulse + accelerating hats, riser into the agenda payoff
    tension(out, 0, t_fill)
    add(out, s_riser(1.0) * 0.16, t_fill - 1.0)
    # agenda fill: one ascending pluck per calendar chip
    for k, tc in enumerate(S.CHIP_T):
        add(out, ks(midi(PLUCK_SCALE[min(k // 2, len(PLUCK_SCALE) - 1)]), 0.9, 0.6) * 0.09, t_fill + tc)
    add(out, pad([midi(50), midi(54), midi(57), midi(62)], t_drop - t_fill + 0.6) * 0.035, t_fill)
    add(out, s_riser(0.8) * 0.14, t_drop - 0.8)
    # drop on "Nova" -> groove until the brand breakdown
    groove(out, t_drop, t_brk)
    add(out, pad([midi(43), midi(50), midi(55), midi(59)], t_cta - t_brk + 0.6) * 0.028, t_brk)
    # CTA: groove returns, resolves on a final chord
    groove(out, t_cta, END - 1.6, gain=0.9)
    final_chord(out, END - 1.6)
    return fade_tail(out[:N], END)


def main():
    vo = place_vo(S.TL, N)
    fx = np.zeros(N, np.float32)
    # hook: message pings + vibration, accelerating chaos
    for k, a in enumerate(S.ARR):
        add(fx, s_msg(sfx.rng.choice([1568, 1760, 1976, 2093, 2349])), a, 0.16 + 0.03 * (k / 20))
        add(fx, s_buzz(), a, 0.1)
    # fill: implosion
    add(fx, s_whoosh(0.4, 600, 6000), ST["fill"] - 0.25, 0.2)
    add(fx, s_pop(400, 120, 0.2), ST["fill"] + 0.25, 0.3)
    # logo
    lg = ST["logo"]
    add(fx, s_whoosh(0.5, 300, 4000), lg - 0.3, 0.15)
    add(fx, s_pop(700, 300, 0.12), lg + 0.05, 0.25)
    add(fx, s_pop(520, 180, 0.15), lg + 0.6, 0.3)
    add(fx, s_pop(1200, 700, 0.06), lg + 0.5, 0.18)
    add(fx, s_impact(1.6), GW("p4", 2) - 0.03, 0.3)
    add(fx, s_shimmer(1568, 8, 0.04), GW("p4", 2), 0.4)
    # link
    lk = ST["link"]; w = lambda i: GW("p5", i)
    add(fx, s_whoosh(), lk - 0.35, 0.14)
    for k in range(9): add(fx, s_tap(), w(1) - 0.1 + k * 0.7 / 9, 0.12)
    for tw in (w(4) - 0.2, w(6) - 0.2):
        add(fx, s_whoosh(0.4, 400, 5000), tw - 0.05, 0.1); add(fx, s_pop(900), tw + 0.6, 0.18)
    add(fx, s_whoosh(0.7, 200, 1800, 0.7), w(9) - 0.3, 0.12)
    add(fx, s_tap(), w(10) - 0.05, 0.4); add(fx, s_tap(), w(12) - 0.05, 0.45)
    add(fx, s_ding((1568, 2093)), w(12) + 0.25, 0.22)
    add(fx, s_ding(), w(13) - 0.2, 0.3)
    # modes
    md = ST["modes"]
    add(fx, s_whoosh(), md - 0.35, 0.14)
    for p_ in ("p7", "p8", "p9"):
        tc = GW(p_, 0) - 0.12
        add(fx, s_whoosh(0.55, 250, 3000), tc - 0.15, 0.16); add(fx, s_impact(0.9), tc + 0.25, 0.1)
    add(fx, s_ding((1318.5, 1760), 0.08, 0.6), GW("p8", 1) + 0.2, 0.14)
    for k in range(6): add(fx, ks(midi(74 + [0, 2, 4, 7, 9, 12][k]), 0.6, 0.6), GW("p9", 0) + 0.3 + k * 0.22, 0.06)
    add(fx, s_ding((2093, 2637), 0.1, 0.8), GW("p9", 6), 0.22)
    # laptop
    lp_ = ST["lap"]
    add(fx, s_whoosh(0.6, 300, 3000), lp_ - 0.3, 0.12)
    w10 = lambda i: GW("p10", i); w11 = lambda i: GW("p11", i)
    for ts in (w10(5) - 0.1, w10(8) - 0.15, w11(0) - 0.15, w11(5) - 0.15, w11(9) - 0.2):
        add(fx, s_whoosh(0.3, 800, 6000), ts - 0.12, 0.08); add(fx, s_tap(), ts, 0.2)
    for k in range(3): add(fx, s_pop(1000 + 150 * k, 700, 0.05), w10(8) - 0.15 + 0.3 + 0.3 * k, 0.15)
    add(fx, s_tap(), w11(4) + 0.05, 0.45); add(fx, s_ding((1568, 2093)), w11(4) + 0.1, 0.24)
    ts2 = w11(5) - 0.15 + (93 - 20) / 40
    add(fx, s_pen(0.45), ts2 - 0.55, 0.12); add(fx, s_ding((1760, 2349)), ts2, 0.22)
    for k in range(8): add(fx, s_pop(600 + 80 * k, 400, 0.05), w11(9) - 0.1 + 0.1 * k, 0.1)
    # brand
    br = ST["brand"]
    add(fx, s_whoosh(0.6, 200, 2500), br - 0.3, 0.14)
    add(fx, s_shimmer(1568, 6, 0.05), GW("p12", 0), 0.35)
    add(fx, s_impact(1.2), GW("p12", 0), 0.14)
    # cta
    ct = ST["cta"]; w13 = lambda i: GW("p13", i)
    add(fx, s_whoosh(), ct - 0.3, 0.14)
    for idx in range(16):
        if idx != S.YOU: add(fx, s_pop(700 + 25 * idx, 400, 0.06), ct + 0.2 + 0.09 * idx, 0.08)
    add(fx, s_shimmer(2093, 5, 0.05), w13(7) - 0.4, 0.25)
    add(fx, s_whoosh(0.6, 300, 5000), w13(8) - 0.3, 0.15)
    add(fx, s_pop(900), w13(12) - 0.1, 0.22)
    add(fx, s_tap(), w13(15) + 0.55, 0.45); add(fx, s_ding((1568, 1976, 2349), 0.1, 1.4), w13(15) + 0.6, 0.24)

    write_mixes(vo, fx, music())
    levels([(1, 4), (5.3, 7), (10, 13), (17, 20), (23, 26), (33, 36), (38, 41)])


if __name__ == "__main__":
    main()
