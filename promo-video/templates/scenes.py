"""<Title of this video>: scenes, timeline, captions.  (Starter template from the promo-video skill.)

Replace the three placeholder scenes with your concept. Keep the structure: PL/SCN -> Timeline -> one
sc_<name>(t) per scene returning an RGB array -> FN/TRANS -> captions -> render_t -> cli.
Steal freely from examples/*/scenes.py (grep for the function you need; don't read them whole).

    mvpy scenes.py stills 0.5 1.2 3.0     -> out/still_*.png + out/sheet.png   (look at sheet.png)
    mvpy scenes.py smoke                  -> random-order frames in fresh processes (cache bugs)
    mvpy scenes.py full cap               -> out/cap_noaudio.mp4 (render with captions)
"""
import os, math
import numpy as np
from mvlib import *
from mvlib.blocks import *
from mvlib.timeline import Timeline
from mvlib.render import compose, Captions, auto_caps, fade_out, cli

CAPTIONS = os.environ.get("CAPTIONS", "1") == "1"

# ---------------------------------------------------------------- timeline (from `vo.py` output, then add air)
PL = {"p1": 0.1, "p2": 2.0, "p3": 4.2}
SCN = [("hook", 0.0), ("logo", 1.9), ("cta", 4.1)]
TL = Timeline(PL, SCN)                      # END = last word + 1.8 s
GW, GE, LW, ST, NX, END = TL.GW, TL.GE, TL.LW, TL.ST, TL.NX, TL.END
TRANS = {"logo": ("flash", .2), "cta": ("push_up", .25)}

# Cache rule: build images lazily inside functions (memoise in a dict). Never rely on an earlier frame having
# run: `full` renders in parallel chunks, each worker starts mid-video with empty caches.


# ================================================================ 1. HOOK: kinetic type on the voice
def sc_hook(t):
    F = Frame(ink_bg(t))
    particles(F, t, n=20)
    words = TL.VW["p1"]
    for k, (w, *_r) in enumerate(words):
        sc, al = pop(t, LW("hook", "p1", k) - 0.05, 0.45)
        F.put(mk(text(w.strip(".,"), 120, WHITE if k == 0 else ACCENT, "Medium", "display"), 540, 760 + 170 * k),
              s=sc * (1 + idle(t, 0.01, 3, k)), a=al)
    return rgb(F)


# ================================================================ 2. LOGO: official build on the brand name
def sc_logo(t):
    F = Frame(ink_bg(t + 3, glows=((540, 900), (900, 1600))))
    particles(F, t + 3, n=24)
    tb = LW("logo", "p2", -1)                 # land the logo on the brand name
    ring(F, 540, 900, 80 + 700 * e_out(prog(t, tb, 0.8)), 8, ACCENT, 0.6 * (1 - prog(t, tb, 0.8)))
    draw_logo(F, 540, 900, 190, t, t0=tb - 0.45, beat=(tb + 0.5,))
    burst(F, 540, 900, t, tb, n=10, dist=420)
    return rgb(F)


# ================================================================ 3. CTA
def sc_cta(t):
    F = Frame(ink_bg(t + 6))
    particles(F, t + 6, n=18)
    cta = BRAND["cta"]
    draw_logo(F, 540, 520, 96, t, t0=-2)
    for k, line in enumerate(cta["headline"]):  # 1-2 short lines
        sc, al = pop(t, 0.15 + 0.12 * k, 0.5, 1.6)
        F.put(mk(text(line, 92, WHITE if k == 0 else ACCENT, "Medium", "display"), 540, 800 + 110 * k), s=sc, a=al)
    tu = LW("cta", "p3", -1) - 0.35
    sc, al = pop(t, tu, 0.5)
    F.put(mk(text(cta["url"], 84, WHITE, "Black"), 540, 1110), s=sc, a=al)
    tap = LW("cta", "p3", -1) + 0.3
    btn = mk(pill(cta["button"], 44, ACCENT, INK, pad=(52, 26), weight="SemiBold"), 540, 1290)
    sb, ab = pop(t, tu + 0.35, 0.5)
    F.put(btn, s=sb * pulse(t, tap, 0.25, -0.06), a=ab)
    ripple(F, 540, 1290, t, tap, color=WHITE, rmax=160)
    return rgb(F)


FN = {"hook": sc_hook, "logo": sc_logo, "cta": sc_cta}

# ---------------------------------------------------------------- captions (no captions where the screen already says it)
CAPS = auto_caps(TL, ["p1"])
CAP = Captions(TL, CAPS, cuts=(ST["logo"],))
frame_at = compose(TL, FN, TRANS)


def render_t(t):
    a = frame_at(t)
    if CAPTIONS:
        a = CAP.draw(a, t)
    return fade_out(a, t, END)


if __name__ == "__main__":
    cli(render_t, END, TL)
