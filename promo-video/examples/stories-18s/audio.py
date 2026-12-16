"""Telemedicine Stories soundtrack: Karla VO + SFX + music in A major, 112 BPM.

Muffled clock-tick tension inside the consultorio -> walls blow out (impact) -> riser -> drop on "Nova"
-> groove under the product beats -> groove again under the CTA -> final chord.
"""
import numpy as np
import scenes as S
from mvlib.sfx import *
from mvlib import sfx

END = S.END
N = int(END * SR)
GW, GE, ST, LW = S.GW, S.GE, S.ST, S.LW
BPM = 112
A_MAJOR = [(45, [57, 61, 64, 69]), (40, [56, 59, 64, 68]), (42, [57, 61, 66, 69]), (38, [57, 62, 66, 69])]  # A E F#m D

T_WALL = ST["hook"] + LW("hook", "p2", "paredes") - 0.12
T_DROP = GW("p3", "Nova")


def music():
    out = np.zeros(N + 4 * SR, np.float32)
    # inside the room: low A drone + pulse, filtered (muffled) so the blow-out opens the sound up
    room = np.zeros_like(out)
    tension(room, 0, T_WALL + 0.1, bpm=BPM, root=33)
    out += lp(room, 900).astype(np.float32)
    # after the walls: airy pad + rising plucks per pin, riser into the drop
    add(out, pad([midi(57), midi(61), midi(64), midi(69)], T_DROP - T_WALL + 0.5) * 0.03, T_WALL)
    for k in range(4):
        add(out, ks(midi([69, 73, 76, 81][k]), 0.9, 0.6) * 0.08, T_WALL + 0.45 + 0.11 * k)
    add(out, s_riser(1.1) * 0.16, T_DROP - 1.1)
    groove(out, T_DROP, ST["cta"], prog=A_MAJOR, bpm=BPM)
    groove(out, ST["cta"], END - 1.6, prog=A_MAJOR, bpm=BPM, gain=0.9)
    final_chord(out, END - 1.6, notes=(33, 45, 52, 57, 61, 64), arp=(69, 73, 76, 81))
    return fade_tail(out[:N], END)


def main():
    vo = place_vo(S.TL, N)
    fx = np.zeros(N, np.float32)
    # hook: clock ticks, wall blow-out, pins
    t = 0.15
    while t < T_WALL - 0.1:
        add(fx, lp(s_tap(), 3000), t, 0.16 if int(t * 2) % 2 == 0 else 0.11); t += 0.5
    add(fx, s_whoosh(0.5, 200, 3000, 0.8), T_WALL - 0.3, 0.12)
    add(fx, s_impact(1.2), T_WALL + 0.05, 0.2)
    add(fx, s_whoosh(0.7, 300, 6000, 0.3), T_WALL, 0.22)
    for k in range(4):
        add(fx, s_pop(900 + 120 * k, 420, 0.08), T_WALL + 0.45 + 0.11 * k, 0.2)
    # logo
    lg = ST["logo"]
    add(fx, s_whoosh(0.45, 600, 6000), lg - 0.2, 0.14)
    add(fx, s_pop(700, 300, 0.12), lg + 0.18, 0.22)
    add(fx, s_pop(520, 180, 0.15), lg + 0.7, 0.26)
    add(fx, s_impact(1.6), T_DROP - 0.03, 0.28)
    add(fx, s_shimmer(1760, 8, 0.04), T_DROP, 0.36)
    # laptop: tap the Telemedicina tab
    t_tap = GW("p4", "telemedicina") - 0.06
    add(fx, s_whoosh(0.5, 300, 4000), ST["lap"] - 0.25, 0.12)
    add(fx, s_whoosh(0.3, 800, 6000), GW("p4", "horarios") - 0.2, 0.07)
    add(fx, s_tap(), t_tap, 0.42)
    add(fx, s_ding((1760, 2217)), t_tap + 0.08, 0.16)
    for k in range(2): add(fx, s_pop(1100 + 150 * k, 700, 0.05), t_tap + 0.6 + 0.1 * k, 0.14)
    # booking from far away
    bk = ST["book"]; w = lambda wd: GW("p5", wd)
    add(fx, s_whoosh(0.6, 250, 3000), bk - 0.3, 0.14)
    add(fx, s_tap(), w("pacientes") - 0.05, 0.4)
    add(fx, s_tap(), w("agendan") + 0.05, 0.4)
    add(fx, s_tap(), w("consulta") - 0.05, 0.42)
    add(fx, s_ding((1568, 2093)), w("consulta") + 0.15, 0.18)
    t_far = w("distancia") - 0.45
    add(fx, s_whoosh(0.7, 200, 2500, 0.6), t_far - 0.05, 0.13)
    add(fx, s_pop(800, 400, 0.08), t_far + 0.2, 0.18)
    for k in range(6): add(fx, ks(midi(76 + [0, 2, 4, 7, 9, 12][k]), 0.5, 0.6), t_far + 0.35 + k * 0.09, 0.05)
    add(fx, s_ding(), t_far + 0.75, 0.24)
    add(fx, s_pop(1000, 500, 0.08), t_far + 0.8, 0.16)
    # call: location chip flips
    cl = ST["call"]; w6 = lambda wd: GW("p6", wd)
    add(fx, s_whoosh(0.5, 300, 3500), cl - 0.25, 0.12)
    add(fx, s_pop(600, 250, 0.12), cl + 0.05, 0.18)
    for k, wd in enumerate(("Atiende", "desde", "donde")):
        add(fx, s_pop(1400 + 200 * k, 900, 0.04), w6(wd) - 0.1, 0.15); add(fx, s_tap(), w6(wd) - 0.09, 0.08)
    add(fx, s_shimmer(2093, 6, 0.04), w6("estés") - 0.05, 0.3)
    # CTA
    ct = ST["cta"]; w7 = lambda wd: GW("p7", wd)
    add(fx, s_whoosh(0.5, 300, 5000), ct - 0.3, 0.14)
    for k in range(7): add(fx, s_pop(700 + 60 * k, 400, 0.06), ct + 0.1 + 0.08 * k, 0.07)
    add(fx, s_pop(900), w7("Nova") - 0.1, 0.2)
    tap = w7("ene") + 0.45
    add(fx, s_tap(), tap, 0.45); add(fx, s_ding((1760, 2217, 2637), 0.1, 1.4), tap + 0.05, 0.24)

    write_mixes(vo, fx, music())
    levels([(0.2, 2.0), (4.5, 7.0), (7.5, 10.0), (10.6, 12.3), (13.0, 15.7)])


if __name__ == "__main__":
    main()
