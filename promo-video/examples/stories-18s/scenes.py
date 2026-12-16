"""Reference video 2: an 18 s Stories cut. Telemedicine for doctors, fictional brand "Nova".

Arc: hook (an office whose walls fly away -> location pins) -> logo (the pins fly into it) -> product on a 3D
laptop (tap a tab, UI changes) -> customer books on a phone, request travels across a map -> call card with a
location chip that flips per word -> CTA with a pin network.
"""
import os, math, random
import numpy as np, cv2
from PIL import Image, ImageDraw, ImageFilter
from mvlib import *
from mvlib import _patch
from mvlib.timeline import Timeline
from mvlib.render import compose, Captions, fade_out, cli

TINT = mix(PRIMARY, WHITE, 0.9)
CAPTIONS = os.environ.get("CAPTIONS", "1") == "1"

# ---------------------------------------------------------------- stand-in product screens
# The originals played real screen recordings here: cut yours with scripts/clips.py and delete this function
# (mvlib's clip_frame then applies). Retune camera targets and glow rects to your own UI.
def clip_frame(name, idx, selected=0):
    key = ("mock", name, selected)
    if key not in _c:
        im = Image.new("RGB", (CW, CH), (8, 16, 30))
        d = ImageDraw.Draw(im)
        def box(r, fill, rad=14, outline=None):
            d.rounded_rectangle(r, radius=rad, fill=fill, outline=outline, width=3)
        def label(x, y, s, size=26, col=(226, 232, 240), w="SemiBold"):
            d.text((x, y), s, font=font(size, w), fill=col, anchor="lm")
        d.rectangle([0, 0, 380, CH], fill=(14, 24, 42))
        label(44, 70, "Nova", 46, ACCENT, "Bold")
        for k, s in enumerate(["Inicio", "Citas", "Horario", "Pacientes", "Analíticas", "Ajustes"]):
            if k == 2: box([12, 180 + 70 * k, 370, 236 + 70 * k], PRIMARY_DEEP, 10)
            label(60, 208 + 70 * k, s)
        label(420, 150, {"price": "Servicios y precios", "conf": "Citas", "sign": "Nota clínica"}.get(name, "Horario"), 56, WHITE, "Bold")
        for k, s in enumerate(["Presencial", "Telemedicina", "A domicilio"]):
            x = 420 + 431 * k
            box([x, 309, x + 410, 405], PRIMARY_DEEP if k == selected else (12, 22, 40), 11, PRIMARY_LIGHT if k == selected else (38, 50, 70))
            label(x + 130, 357, s, 30)
        for k, day in enumerate(["Lunes", "Martes", "Miércoles", "Jueves", "Viernes"]):
            y = 450 + 92 * k
            box([420, y, 1712, y + 76], (14, 24, 42), 12)
            label(450, y + 38, day)
            label(700, y + 38, "17:00 - 20:00" if selected == 1 else "08:00 - 12:00")
            box([1590, y + 14, 1696, y + 62], PRIMARY, 10)
            label(1612, y + 38, "L 900" if name == "price" else "Editar", 22, WHITE)
        if name in ("conf", "sign"):
            box([560, 300, 1200, 800], (18, 30, 52), 24, (60, 80, 110))
            label(600, 370, "Cita · Jue 15, 09:00" if name == "conf" else "Nota de consulta", 36, WHITE, "Bold")
            for k in range(4): box([600, 440 + 50 * k, 1150 - 90 * (k % 2), 462 + 50 * k], (40, 56, 84), 8)
            box([700, 680, 1030, 750], PRIMARY, 14)
            label(790, 715, "Confirmar" if name == "conf" else "Firmar", 30, WHITE)
        _c[key] = np.asarray(im)
    return _c[key]

# ---------------------------------------------------------------- voice timeline
PL = {"p1": 0.05, "p2": 1.4, "p3": 3.45, "p4": 5.25, "p5": 7.4, "p6": 10.55, "p7": 12.85}
SCN = [("hook", 0.0), ("logo", 3.35), ("lap", 5.15), ("book", 7.3), ("call", 10.45), ("cta", 12.75)]
TL0 = Timeline(PL, SCN, 30)
END = round(TL0.GE("p7", -1) + 1.9, 2)
TRANS = {"logo": ("flash", .2), "lap": ("zoom", .22), "book": ("push_left", .25), "call": ("fade", .22),
         "cta": ("push_up", .25)}
TL = Timeline(PL, SCN, END)
GW, GE, LW, ST, NX = TL.GW, TL.GE, TL.LW, TL.ST, TL.NX
_c = {}


def rgb(F):
    return np.asarray(F.im.convert("RGB"))


def pin_glyph(size, col=PRIMARY_LIGHT, dot=WHITE):
    k = ("pin", size, col, dot)
    if k not in _c:
        s = size
        _c[k] = _patch(s, s * 1.3, lambda d, ss: (d.ellipse([0, 0, s * ss, s * ss], fill=col + (255,)),
                                                  d.polygon([(s * .12 * ss, s * .72 * ss), (s * .88 * ss, s * .72 * ss), (s * .5 * ss, s * 1.3 * ss)], fill=col + (255,)),
                                                  d.ellipse([s * .3 * ss, s * .3 * ss, s * .7 * ss, s * .7 * ss], fill=dot + (255,))))
    return _c[k]


def ground_ripple(F, x, y, r, col, a, fill=False):
    """Flattened ellipse on the 'ground' under a pin (perspective ripple)."""
    if a <= 0: return
    w, h = 2 * r + 8, 0.7 * r + 8
    im = _patch(w, h, lambda d, ss: d.ellipse([4 * ss, 4 * ss, (w - 4) * ss, (h - 4) * ss], fill=col + (int(110 * a),)) if fill
                else d.ellipse([4 * ss, 4 * ss, (w - 4) * ss, (h - 4) * ss], outline=col + (int(255 * a),), width=3 * ss))
    F.over(im, x - w / 2, y - h / 2)


def check_pill(txt, size, bg, fg, pad=(28, 14), weight="SemiBold"):
    """Pill with a drawn check mark: Geist has no U+2713 glyph, so "✓ ..." renders as a tofu box."""
    k = ("chk", txt, size, bg, fg)
    if k in _c: return _c[k]
    tl = text(txt, size, fg, weight)
    cs = int(size * 0.9)
    ck = _patch(cs, cs, lambda d, ss: d.line([(cs * .12 * ss, cs * .52 * ss), (cs * .4 * ss, cs * .8 * ss), (cs * .9 * ss, cs * .2 * ss)],
                                              fill=fg + (255,), width=int(cs * .16 * ss), joint="curve"))
    gap = int(size * 0.45)
    w, h = cs + gap + tl.width + 2 * pad[0], max(tl.height, cs) + 2 * pad[1]
    im = rrect(w, h, h / 2, bg)
    o = (im.width - w) // 2
    im.alpha_composite(ck, (o + pad[0], int((im.height - cs) / 2)))
    im.alpha_composite(tl, (o + pad[0] + cs + gap, int((im.height - tl.height) / 2)))
    _c[k] = im
    return im


def loc_pin(F, x, y, label, t, t0, col=PRIMARY_LIGHT):
    """Map pin that drops in with a pulse ring and a glass label."""
    p = prog(t, t0, 0.45)
    if p <= 0: return
    sc, al = pop(t, t0, 0.45, 2.4)
    rp = prog(t, t0 + 0.15, 0.9)
    if 0 < rp < 1: ground_ripple(F, x, y + 2, 16 + 70 * e_out(rp), col, (1 - rp) * 0.9)
    ground_ripple(F, x, y + 2, 14, col, 0.6 * al, fill=True)
    F.put(mk(pin_glyph(54, col), x, y - 40), dy=-60 * (1 - e_out(p)), s=sc, a=al, anchor=(x, y))
    k = ("lab", label)
    if k not in _c:
        _c[k] = pill(label, 30, (14, 34, 56, 235), WHITE, pad=(24, 12), weight="SemiBold", outline=(255, 255, 255, 50))
    lp_ = prog(t, t0 + 0.12, 0.35)
    F.put(mk(_c[k], x, y + 58), a=clamp(lp_ * 3), dy=16 * (1 - e_out(lp_)))


# ================================================================ 1. HOOK: the consultorio loses its walls
VP = (540, 820)
BX0, BX1, BY0, BY1 = 250, 830, 520, 1040          # back wall
FX0, FX1, FY0, FY1 = -90, 1170, 40, 1880           # front opening (off-screen corners)
WALLC = dict(back=(232, 239, 246), left=(206, 219, 233), right=(196, 211, 228), ceil=(220, 230, 241), floor=(170, 190, 212))


def _poly_layer(pts, fn):
    """RGBA layer cropped to the polygon bbox. fn(d, ss, ox, oy) draws; returns mk-able (img, cx, cy)."""
    xs = [p[0] for p in pts]; ys = [p[1] for p in pts]
    x0, y0, x1, y1 = math.floor(min(xs)), math.floor(min(ys)), math.ceil(max(xs)), math.ceil(max(ys))
    im = _patch(x1 - x0, y1 - y0, lambda d, ss: fn(d, ss, x0, y0))
    return im, (x0 + x1) / 2, (y0 + y1) / 2


def _side(u, v, right):
    """Point on a side wall: u = depth 0 (back) .. 1 (front), v = 0 (floor) .. 1 (ceiling)."""
    x = lerp(BX1 if right else BX0, FX1 if right else FX0, u)
    yf = lerp(BY1, FY1, u); yc = lerp(BY0, FY0, u)
    return (x, lerp(yf, yc, v))


def room_layers():
    if "room" in _c: return _c["room"]
    L = {}
    def P(pts, ss, ox, oy): return [((x - ox) * ss, (y - oy) * ss) for x, y in pts]
    # back wall: diploma, window with blinds, plaque
    back = [(BX0, BY0), (BX1, BY0), (BX1, BY1), (BX0, BY1)]
    def fb(d, ss, ox, oy):
        d.polygon(P(back, ss, ox, oy), fill=WALLC["back"] + (255,))
        d.rectangle(P([(BX0, BY1 - 70), (BX1, BY1)], ss, ox, oy), fill=(214, 225, 237, 255))
        d.rectangle(P([(285, 600), (405, 700)], ss, ox, oy), fill=(255, 255, 255, 255), outline=PRIMARY_DEEP + (255,), width=6 * ss)
        for k in range(3):
            d.rectangle(P([(305, 625 + 20 * k), (385 - 18 * k, 633 + 20 * k)], ss, ox, oy), fill=SL400 + (255,))
        d.ellipse(P([(330, 680), (360, 710)], ss, ox, oy), fill=AMBER + (255,))
        d.rectangle(P([(455, 585), (625, 735)], ss, ox, oy), fill=(150, 200, 232, 255), outline=(250, 252, 255, 255), width=8 * ss)
        for k in range(9):
            d.line(P([(459, 594 + 15 * k), (621, 594 + 15 * k)], ss, ox, oy), fill=(236, 244, 250, 255), width=5 * ss)
        d.rounded_rectangle(P([(470, 545), (610, 572)], ss, ox, oy), radius=6 * ss, fill=PRIMARY_DEEP + (255,))
    L["back"] = _poly_layer(back, fb)
    # left wall: poster with cross + cabinet
    left = [(FX0, FY0), (BX0, BY0), (BX0, BY1), (FX0, FY1)]
    def fl(d, ss, ox, oy):
        d.polygon(P(left, ss, ox, oy), fill=WALLC["left"] + (255,))
        q = [_side(.25, .78, False), _side(.55, .78, False), _side(.55, .45, False), _side(.25, .45, False)]
        d.polygon(P(q, ss, ox, oy), fill=(255, 255, 255, 255))
        c = [_side(.36, .67, False), _side(.44, .67, False), _side(.44, .55, False), _side(.36, .55, False)]
        d.polygon(P(c, ss, ox, oy), fill=PRIMARY + (255,))
        q = [_side(.05, .34, False), _side(.3, .34, False), _side(.3, 0, False), _side(.05, 0, False)]
        d.polygon(P(q, ss, ox, oy), fill=(236, 242, 248, 255))
        d.line(P([_side(.05, .17, False), _side(.3, .17, False)], ss, ox, oy), fill=SL400 + (255,), width=3 * ss)
    L["left"] = _poly_layer(left, fl)
    # right wall: door
    right = [(BX1, BY0), (FX1, FY0), (FX1, FY1), (BX1, BY1)]
    def fr(d, ss, ox, oy):
        d.polygon(P(right, ss, ox, oy), fill=WALLC["right"] + (255,))
        q = [_side(.22, .72, True), _side(.5, .72, True), _side(.5, 0, True), _side(.22, 0, True)]
        d.polygon(P(q, ss, ox, oy), fill=PRIMARY_DARK + (255,))
        q2 = [_side(.25, .68, True), _side(.47, .68, True), _side(.47, .02, True), _side(.25, .02, True)]
        d.polygon(P(q2, ss, ox, oy), outline=PRIMARY_DEEP + (255,), width=4 * ss)
        hx, hy = _side(.44, .33, True)
        d.ellipse(P([(hx - 9, hy - 9), (hx + 9, hy + 9)], ss, ox, oy), fill=AMBER100 + (255,))
    L["right"] = _poly_layer(right, fr)
    ceil = [(FX0, FY0), (FX1, FY0), (BX1, BY0), (BX0, BY0)]
    def fc(d, ss, ox, oy):
        d.polygon(P(ceil, ss, ox, oy), fill=WALLC["ceil"] + (255,))
        u0, u1 = .35, .65
        q = [(lerp(BX0, FX0, u0) + 160, lerp(BY0, FY0, u0)), (lerp(BX1, FX1, u0) - 160, lerp(BY0, FY0, u0)),
             (lerp(BX1, FX1, u1) - 230, lerp(BY0, FY0, u1)), (lerp(BX0, FX0, u1) + 230, lerp(BY0, FY0, u1))]
        d.polygon(P(q, ss, ox, oy), fill=(255, 255, 250, 255))
    L["ceil"] = _poly_layer(ceil, fc)
    floor = [(BX0, BY1), (BX1, BY1), (FX1, FY1), (FX0, FY1)]
    def ff(d, ss, ox, oy):
        d.polygon(P(floor, ss, ox, oy), fill=WALLC["floor"] + (255,))
        for k in range(1, 8):
            d.line(P([(lerp(BX0, BX1, k / 8), BY1), (lerp(FX0, FX1, k / 8), FY1)], ss, ox, oy), fill=(190, 207, 225, 255), width=3 * ss)
        for u in (.08, .2, .36, .58, .85):
            d.line(P([(lerp(BX0, FX0, u), lerp(BY1, FY1, u)), (lerp(BX1, FX1, u), lerp(BY1, FY1, u))], ss, ox, oy), fill=(190, 207, 225, 255), width=3 * ss)
    L["floor"] = _poly_layer(floor, ff)
    _c["room"] = L
    return L


def desk_img():
    """Desk + monitor + chair group (stays when the walls go). Canvas 640x430, desk top at y=250."""
    if "desk" in _c: return _c["desk"]
    def fn(d, ss):
        S = lambda *v: [x * ss for x in v]
        d.ellipse(S(40, 400, 600, 430), fill=(20, 40, 70, 60))                                     # floor shadow
        d.rounded_rectangle(S(70, 250, 570, 282), radius=10 * ss, fill=(250, 252, 255, 255))      # desk top
        d.rectangle(S(70, 278, 570, 290), fill=(205, 216, 230, 255))
        d.rectangle(S(95, 288, 125, 430), fill=(120, 138, 160, 255)); d.rectangle(S(515, 288, 545, 430), fill=(120, 138, 160, 255))
        d.rounded_rectangle(S(380, 285, 545, 400), radius=8 * ss, fill=(228, 236, 245, 255))      # drawers
        d.line(S(390, 340, 535, 340), fill=(190, 204, 220, 255), width=3 * ss)
        d.rounded_rectangle(S(205, 60, 435, 205), radius=12 * ss, fill=(18, 26, 38, 255))         # monitor
        d.rectangle(S(305, 205, 335, 250), fill=(120, 138, 160, 255)); d.rounded_rectangle(S(265, 240, 375, 252), radius=5 * ss, fill=(120, 138, 160, 255))
        d.rounded_rectangle(S(100, 196, 150, 250), radius=8 * ss, fill=(250, 252, 255, 255))     # mug
        d.ellipse(S(455, 150, 535, 230), fill=(16, 150, 110, 255)); d.ellipse(S(480, 120, 545, 190), fill=(30, 175, 130, 255))  # plant
        d.rounded_rectangle(S(470, 205, 525, 252), radius=8 * ss, fill=PRIMARY + (255,))
    im = _patch(640, 430, fn)
    _c["desk"] = im
    return im


def monitor_screen(t):
    """Little calendar UI on the monitor so the desk reads as 'medical practice'."""
    im = Image.new("RGBA", (214, 129), (10, 22, 38, 255))
    d = ImageDraw.Draw(im)
    d.rectangle([0, 0, 38, 129], fill=(18, 34, 54, 255))
    for k in range(4): d.rounded_rectangle([8, 14 + 18 * k, 30, 22 + 18 * k], radius=3, fill=(60, 80, 105, 255))
    for c in range(4):
        for r in range(4):
            on = (c * 5 + r * 3) % 4 != 0
            if on: d.rounded_rectangle([48 + c * 41, 12 + r * 28, 84 + c * 41, 34 + r * 28], radius=4, fill=(PRIMARY if (c + r) % 3 else PRIMARY_LIGHT) + (255,))
    return im


def clock(F, cx, cy, r, t):
    disc(F, cx, cy, r + 6, PRIMARY_DEEP, 1); disc(F, cx, cy, r, WHITE, 1)
    for k in range(12):
        a = k / 12 * 2 * math.pi
        disc(F, cx + math.sin(a) * r * .8, cy - math.cos(a) * r * .8, 2.6, SL500, 1)
    def hand(d, ss, ang, ln, w, col):
        c = (r + 4) * ss
        d.line([c, c, c + math.sin(ang) * ln * ss, c - math.cos(ang) * ln * ss], fill=col + (255,), width=int(w * ss))
    m = t * 2 * math.pi * 0.9; h = m / 12 + 1.3
    F.over(_patch(2 * r + 8, 2 * r + 8, lambda d, ss: (hand(d, ss, h, r * .5, 6, INK), hand(d, ss, m, r * .78, 4, INK),
                                                         hand(d, ss, m * 6, r * .82, 2, RED))), cx - r - 4, cy - r - 4)
    disc(F, cx, cy, 5, INK, 1)


PINS = [(215, 470, "Tegucigalpa"), (845, 560, "San Pedro Sula"), (190, 1190, "Desde casa"), (870, 1250, "La Ceiba")]


def sc_hook(t):
    tf = LW("hook", "p2", "paredes") - 0.12            # walls go
    fp = prog(t, tf, 0.62)
    F = Frame(ink_bg(t, glows=((540, 820), (900, 1600))))
    if fp > 0.15:
        particles(F, t, n=22, alpha=(0.12, 0.4) if fp > 0.5 else (0.05, 0.15))
        # dotted map grid fading in
        mp = _c.get("dots")
        if mp is None:
            rnd = random.Random(3)
            def fn(d, ss):
                for y in range(0, 1920, 46):
                    for x in range(0, 1080, 46):
                        n = 0.5 + 0.5 * math.sin(x * 0.006 + 1.3) * math.cos(y * 0.004 - 0.4) + rnd.uniform(-.15, .15)
                        if n > 0.55: d.ellipse([(x - 3) * ss, (y - 3) * ss, (x + 3) * ss, (y + 3) * ss], fill=ACCENT + (60,))
            mp = _patch(1080, 1920, fn, ss=1); _c["dots"] = mp
        F.put(mk(mp, 540, 960), a=clamp((fp - 0.15) * 2) * 0.9, s=1.02 + 0.02 * math.sin(t))
    L = room_layers()
    lift = e_out(prog(t, tf + 0.25, 0.7))
    # walls (inward breath before they blow out)
    breath = -18 * math.sin(math.pi * prog(t, tf - 0.25, 0.25))
    ein = e_in(fp)
    order = [("floor", 0.0, (0, 1300), 0), ("ceil", 0.03, (0, -1300), 0), ("left", 0.0, (-1250, 120), -28),
             ("right", 0.0, (1250, 120), 28), ("back", 0.08, (0, 0), 0)]
    for nm, dl, (mx, my), rot in order:
        img, cx, cy = L[nm]
        e = e_in(prog(t, tf + dl, 0.55))
        if e >= 1: continue
        if nm == "back":
            F.put(mk(img, cx, cy), s=1 - 0.85 * e, a=1 - e, anchor=VP)
            if e < 0.6:
                clock(F, *(lerp(v, VP[i], e) for i, v in enumerate((745, 650))), int(48 * (1 - 0.85 * e)), t)
            continue
        bx = breath * (-1 if nm == "left" else 1 if nm == "right" else 0)
        by = breath * (-1 if nm == "ceil" else 1 if nm == "floor" else 0)
        F.put(mk(img, cx, cy), dx=mx * e + bx, dy=my * e + by, rot=rot * e, a=1 - 0.3 * e)
    # light beam glow from the ceiling panel
    if fp < 1:
        g = _c.get("lamp")
        if g is None:
            g = Image.new("RGBA", (900, 700), (0, 0, 0, 0)); ImageDraw.Draw(g).ellipse([200, 150, 700, 550], fill=(255, 250, 235, 60))
            g = g.filter(ImageFilter.GaussianBlur(90)); _c["lamp"] = g
        F.put(mk(g, 540, 640), a=(1 - fp) * (0.8 + 0.2 * math.sin(t * 9)))
    # desk group: stays, then floats up and shrinks into the middle of the "world"
    dy_ = lerp(0, -40, lift) + idle(t, 6, 3) * lift
    ds = lerp(1.0, 0.82, lift)
    D = mk(desk_img(), 540, 1040 - 250 + 215)
    F.put(D, dy=dy_, s=ds, anchor=(540, 1040))
    scr = monitor_screen(t)
    F.put(mk(scr, 540, 922.5), dy=dy_, s=ds, anchor=(540, 1040))
    if lift > 0:
        sx = lambda x: 540 + (x - 540) * ds; sy_ = lambda y: 1040 + (y - 1040) * ds + dy_
        glow_box(F, tuple(round(v) for v in (sx(425), sy_(850), sx(655), sy_(995))), ACCENT, lift * (0.5 + 0.2 * math.sin(t * 5)), rad=14, width=3)
    # dust burst as the walls leave
    if 0 < fp < 1:
        burst(F, 540, 900, t, tf + 0.05, n=14, dist=620, r=20, seed=5, dur=0.8)
    # signal lines monitor -> pins, then the pins
    mx_, my_ = 540, 1040 + (900 - 1040) * ds + dy_
    for k, (x, y, lab) in enumerate(PINS):
        u = e_out(prog(t, tf + 0.4 + 0.11 * k, 0.4))
        if u <= 0: continue
        n = int(math.dist((mx_, my_), (x, y)) / 24)
        for i in range(1, int(n * u)):
            s_ = (i + (t * 2.5) % 1) / n
            if s_ < u: disc(F, lerp(mx_, x, s_), lerp(my_, y, s_), 3, ACCENT, 0.45)
    for k, (x, y, lab) in enumerate(PINS):
        loc_pin(F, x, y, lab, t, tf + 0.45 + 0.11 * k)
    cam = 1 + 0.07 * clamp(t / tf) * (1 - lift)
    a = rgb(F)
    return zoom_arr(a, cam, 540, 860) if cam > 1.001 else a


# ================================================================ 2. LOGO: pins fly into the logo's own pin
def sc_logo(t):
    F = Frame(ink_bg(t + 4, glows=((540, 860), (150, 1700))))
    particles(F, t + 4, n=22)
    tw = LW("logo", "p3", "Nova") - 0.1
    hp = clamp((t - 0.05) / 0.5)
    halo = _c.get("halo")
    if halo is None:
        halo = Image.new("RGBA", (900, 900), (0, 0, 0, 0))
        ImageDraw.Draw(halo).ellipse([250, 250, 650, 650], fill=PRIMARY_LIGHT + (110,))
        halo = halo.filter(ImageFilter.GaussianBlur(110)); _c["halo"] = halo
    F.put(mk(halo, 540, 860), a=hp * (0.8 + 0.2 * math.sin(t * 3)))
    # the four pins from the hook converge on the logo mark
    mx, my = 540, 860
    for k, (x, y, _l) in enumerate(PINS):
        p = e_inout(prog(t, 0.0 + 0.03 * k, 0.32))
        if p >= 1: continue
        F.put(mk(pin_glyph(54), lerp(x, mx, p), lerp(y - 40, my, p)), s=1 - 0.6 * p, a=1 - p * p, rot=p * (40 if k % 2 else -40))
    draw_logo(F, 540, 860, 230, t, t0=tw - 0.2, beat=(tw + 0.5,))
    burst(F, 540, 860, t, tw + 0.25, n=12, dist=460, r=22, seed=3)
    rp = prog(t, tw + 0.2, 0.8)
    if 0 < rp < 1: ring(F, 540, 860, 160 + 600 * e_out(rp), 5, ACCENT, (1 - rp) * 0.7)
    lab = text("TELEMEDICINA", 38, ACCENT, "Medium", "mono", track=14)
    lp_ = prog(t, tw + 0.35, 0.5)
    F.put(mk(lab, 540, 1050), a=lp_, dy=20 * (1 - e_out(lp_)))
    return rgb(F)


# ================================================================ 3. LAPTOP: real schedule editor, tap "Telemedicina"
TAB_P = (420, 309, 832, 405); TAB_T = (851, 309, 1261, 405)
ICO_P = (441, 330, 496, 385); ICO_T = (871, 330, 926, 385)
def sched_frames():
    """(first tab selected, second tab selected)."""
    return clip_frame("sched", 30, 0), clip_frame("sched", 30, 1)


def sc_lap(t):
    S0 = ST["lap"]; T = t + S0
    t_h = GW("p4", "horarios") - 0.1
    t_tap = GW("p4", "telemedicina") - 0.06
    base, tele = sched_frames()
    content = tele if T >= t_tap else base
    keys = [(S0, (1000, 520), 1.05), (t_h, (1040, 330), 1.5), (t_tap - 0.15, (1056, 355), 1.85), (t_tap + 0.45, (1056, 355), 1.85),
            (t_tap + 0.95, (980, 520), 1.4), (99, (980, 520), 1.4)]
    for k in range(len(keys) - 1):
        ta, pa, za = keys[k]; tb, pb, zb = keys[k + 1]
        if T <= tb:
            u = e_inout(clamp((T - ta) / max(1e-3, tb - ta)))
            cam = ((lerp(pa[0], pb[0], u), lerp(pa[1], pb[1], u)), lerp(za, zb, u)); break
    F0 = Frame(ink_bg(t + 6, glows=((540, 860), (900, 1700)))); particles(F0, t + 6, n=20)
    arr, H = laptop(F0.im, content, t, cam, flash=0.6 * (1 - clamp(abs(T - t_tap) / 0.1)))
    if T >= t_tap:
        arr = poly_glow(arr, screen_poly(H, TAB_T), ACCENT, 0.9 * (0.75 + 0.25 * math.sin((T - t_tap) * 8)))
    if T >= t_tap + 0.6:
        for y in (672, 856):
            arr = poly_glow(arr, screen_poly(H, (684, y - 26, 905, y + 26)), PRIMARY_LIGHT, clamp((T - t_tap - 0.6) / 0.25) * 0.8, width=3)
    F = Frame(arr)
    tp = screen_poly(H, TAB_T).mean(0)
    ripple(F, tp[0], tp[1], T, t_tap, color=WHITE, rmax=120, width=7, dur=0.55)
    # label chip
    pin = clamp((T - (S0 + 0.15)) / 0.3)
    lab = "Horario de telemedicina" if T >= t_tap else "Tu horario"
    F.put(mk(pill(lab, 48, PRIMARY, WHITE, pad=(40, 18), weight="Bold"), 540, 300), dy=40 * (1 - e_out(pin)),
          a=pin, s=(0.9 + 0.1 * e_back(pin)) * pulse(T, t_tap, 0.3, 0.08))
    return rgb(F)


# ================================================================ 4. BOOK: patient books a telemedicine slot from far away
PRW, PRH = 520, 980
SLOTS = ["16:00", "16:30", "17:00", "17:30", "18:00", "18:30"]


def profile_page(tele, slot):
    key = ("prof", tele, slot)
    if key in _c: return _c[key]
    sw, sh = PRW - 36, PRH - 36
    ss = 2
    im = Image.new("RGBA", (sw * ss, sh * ss), SL50 + (255,))
    d = ImageDraw.Draw(im)
    def T(x, y, s, txt, col, w="Medium", fam="ui", anchor="la"):
        d.text((x * ss, y * ss), txt, font=font(s * ss, w, fam), fill=col + (255,), anchor=anchor)
    def R(x0, y0, x1, y1, r, fill=None, outline=None, wd=2):
        d.rounded_rectangle([x0 * ss, y0 * ss, x1 * ss, y1 * ss], radius=r * ss, fill=fill, outline=outline, width=wd * ss)
    R(20, 58, sw - 20, 100, 21, fill=SL200 + (255,))
    T(sw / 2, 79, 17, "nova.example/dr/dra-elena-ruiz", SL500, "Medium", "mono", "mm")
    d.ellipse([(sw / 2 - 54) * ss, 124 * ss, (sw / 2 + 54) * ss, 232 * ss], fill=TINT + (255,))
    T(sw / 2, 178, 38, "ER", PRIMARY, "SemiBold", "ui", "mm")
    T(sw / 2, 270, 34, "Dra. Elena Ruiz", INK, "SemiBold", "display", "mm")
    T(sw / 2, 310, 20, "Medicina interna · Tegucigalpa", SL500, "Medium", "ui", "mm")
    T(22, 352, 17, "MODALIDAD", SL500, "SemiBold", "mono")
    chips = ["Presencial", "Telemedicina", "A domicilio"]
    xs = [20, 170, 334]; ws = [138, 152, 130]
    geo = {}
    for i, (x, w, c) in enumerate(zip(xs, ws, chips)):
        sel = (i == 1 and tele) or (i == 0 and not tele)
        R(x, 380, x + w, 420, 20, fill=(PRIMARY if sel else TINT) + (255,))
        T(x + w / 2, 400, 17, c, WHITE if sel else PRIMARY_DARK, "SemiBold", "ui", "mm")
        geo[c] = (x, 380, x + w, 420)
    R(20, 440, sw - 20, 540, 22, fill=(255, 255, 255, 255), outline=SL200 + (255,))
    T(42, 462, 22, "Teleconsulta" if tele else "Consulta general", INK, "SemiBold")
    T(42, 500, 18, "En línea, desde tu casa" if tele else "Clínica Central", SL500, "Medium")
    T(sw - 42, 490, 21, "L 550" if tele else "L 800", INK, "Bold", "ui", "rm")
    days = [("Lun", "12"), ("Mar", "13"), ("Mié", "14"), ("Jue", "15"), ("Vie", "16")]
    dw = (sw - 40 - 4 * 10) / 5
    for i, (a, b) in enumerate(days):
        x = 20 + i * (dw + 10); sel = i == 3
        R(x, 560, x + dw, 632, 16, fill=(INK if sel else (255, 255, 255)) + (255,), outline=None if sel else SL200 + (255,))
        T(x + dw / 2, 581, 15, a, (SL200 if sel else SL500), "Medium", "ui", "mm")
        T(x + dw / 2, 609, 23, b, (WHITE if sel else INK), "SemiBold", "ui", "mm")
    sw3 = (sw - 40 - 2 * 12) / 3
    for i, s_ in enumerate(SLOTS):
        x = 20 + (i % 3) * (sw3 + 12); y = 652 + (i // 3) * 62
        on = s_ == slot
        R(x, y, x + sw3, y + 50, 14, fill=(PRIMARY if on else (255, 255, 255)) + (255,), outline=None if on else SL200 + (255,))
        T(x + sw3 / 2, y + 25, 20, s_, WHITE if on else INK, "SemiBold" if on else "Medium", "ui", "mm")
        geo[s_] = (x, y, x + sw3, y + 50)
    R(20, 800, sw - 20, 866, 18, fill=PRIMARY + (255,))
    T(sw / 2, 833, 24, "Agendar cita", WHITE, "SemiBold", "ui", "mm")
    geo["btn"] = (20, 800, sw - 20, 866)
    page = im.resize((sw, sh), Image.LANCZOS)
    m = _patch(sw, sh, lambda dd, s2: dd.rounded_rectangle([0, 0, sw * s2 - 1, sh * s2 - 1], radius=64 * s2, fill=(255, 255, 255, 255)))
    page.putalpha(m.split()[3])
    body = rrect(PRW, PRH, 82, (16, 20, 28), outline=(70, 82, 100, 255), ow=3, shadow=40, shadow_a=200)
    pad = (body.width - PRW) // 2
    body.alpha_composite(page, (pad + 18, pad + 18))
    isl = rrect(140, 38, 19, (0, 0, 0, 255))
    body.alpha_composite(isl, (int(body.width / 2 - isl.width / 2), pad + 30))
    _c[key] = (body, geo, pad + 18)
    return _c[key]


def video_glyph(size, col=WHITE):
    k = ("vid", size, col)
    if k not in _c:
        s = size
        _c[k] = _patch(s, s, lambda d, ss: (d.rounded_rectangle([s * .04 * ss, s * .24 * ss, s * .66 * ss, s * .76 * ss], radius=s * .12 * ss, fill=col + (255,)),
                                            d.polygon([(s * .7 * ss, s * .5 * ss), (s * .96 * ss, s * .3 * ss), (s * .96 * ss, s * .7 * ss)], fill=col + (255,))))
    return _c[k]


def request_card():
    if "req" not in _c:
        w, h = 600, 214
        card = rrect(w, h, 34, (255, 255, 255, 255), shadow=30, shadow_a=170)
        p = (card.width - w) // 2
        ic = rrect(56, 56, 16, PRIMARY + (255,)); ip = (ic.width - 56) // 2
        ic.alpha_composite(video_glyph(34), (ip + 11, ip + 11))
        card.alpha_composite(ic, (p + 26 - ip, p + 24 - ip))
        card.alpha_composite(text("Portal médico", 24, SL500, "Medium"), (p + 98, p + 36))
        card.alpha_composite(text("Nueva solicitud de cita", 32, INK, "SemiBold"), (p + 28, p + 96))
        card.alpha_composite(text("Jue 15 · 17:00 · Telemedicina", 24, SL500, "Medium"), (p + 28, p + 142))
        b = pill("Confirmar", 24, PRIMARY, WHITE, pad=(24, 10), weight="SemiBold")
        card.alpha_composite(b, (p + w - b.width - 18, p + 18))
        _c["req"] = card
    return _c["req"]


def dashed_arc(F, p0, p1, bend, u, t, col=ACCENT):
    """Quadratic arc p0->p1 drawn up to fraction u as moving dashes; returns the head point."""
    cx_, cy_ = (p0[0] + p1[0]) / 2 + bend[0], (p0[1] + p1[1]) / 2 + bend[1]
    def q(s): return ((1 - s) ** 2 * p0[0] + 2 * (1 - s) * s * cx_ + s * s * p1[0], (1 - s) ** 2 * p0[1] + 2 * (1 - s) * s * cy_ + s * s * p1[1])
    n = 42
    for i in range(int(n * u)):
        s = (i + (t * 3) % 1) / n
        if s > u: break
        x, y = q(s); disc(F, x, y, 5, col, 0.9)
    return q(u)


def sc_book(t):
    F = Frame(ink_bg(t + 8, glows=((540, 760), (900, 1600))))
    particles(F, t + 8, n=20)
    w = lambda wd: LW("book", "p5", wd)
    t_mod = w("pacientes") - 0.05; t_slot = w("agendan") + 0.05; t_btn = w("consulta") - 0.05
    t_far = w("distancia") - 0.45
    far = e_inout(prog(t, t_far, 0.65))
    tele = t >= t_mod; slot = "17:00" if t >= t_slot else None
    body, geo, off = profile_page(tele, slot)
    pp = prog(t, 0.0, 0.6)
    ps = lerp(1.0, 0.66, far)
    pcx, pcy = lerp(540, 330, far), lerp(930, 1090, far)
    pdy = 1100 * (1 - e_back(pp, 1.1)) + idle(t, 6, 3.5)
    F.put(mk(body, pcx, pcy), dy=pdy, s=ps, rot=lerp(0, -4, far))
    def gpt(box):
        x0, y0, x1, y1 = box
        lx = -body.width / 2 + off + (x0 + x1) / 2; ly = -body.height / 2 + off + (y0 + y1) / 2
        return pcx + lx * ps, pcy + ly * ps + pdy
    x, y = gpt(geo["Telemedicina"]); ripple(F, x, y, t, t_mod, rmax=80, width=5)
    if tele and far < 0.2: sparkle(F, x + 80, y - 26, 18 * (1 - prog(t, t_mod, 0.4)), ACCENT, 1 - prog(t, t_mod, 0.4))
    x, y = gpt(geo["17:00"]); ripple(F, x, y, t, t_slot, rmax=70, width=5)
    x, y = gpt(geo["btn"]); ripple(F, x, y, t, t_btn, rmax=120, width=6, color=ACCENT)
    tp2 = prog(t, t_btn + 0.2, 0.3)
    if tp2 > 0 and far < 1:
        toast = check_pill("Solicitud enviada", 26, EMER, WHITE)
        F.put(mk(toast, pcx, pcy - 545 * ps + pdy), dy=-30 * (1 - e_out(tp2)), a=clamp(tp2 * 3) * (1 - far))
    # distance: arc from patient's phone (La Ceiba) to the doctor's portal (Tegucigalpa)
    if far > 0:
        A, B = (250, 640), (850, 700)
        loc_pin(F, *A, "La Ceiba", t, t_far + 0.2, col=ACCENT)
        u = e_out(prog(t, t_far + 0.35, 0.55))
        if u > 0:
            hx, hy = dashed_arc(F, (A[0] + 30, A[1] - 70), (B[0] - 30, B[1] - 70), (0, -150), u, t)
            if u < 1: disc(F, hx, hy, 10, WHITE, 1)
        rp = prog(t, t_far + 0.75, 0.45)
        if rp > 0:
            F.put(mk(request_card(), 560, 400), s=lerp(0.5, 0.86, e_back(rp, 1.5)), a=clamp(rp * 3), rot=lerp(-6, -2, e_out(rp)) + idle(t, 0.6, 3))
            if rp < 1: ring(F, 560, 400, 80 + 320 * rp, 6, ACCENT, 1 - rp)
        loc_pin(F, *B, "Tegucigalpa", t, t_far + 0.8)
    return rgb(F)


# ================================================================ 5. CALL: attend from wherever you are
LOCS = [("En tu clínica", 0), ("En casa", 1), ("De viaje", 2), ("Donde estés", 3)]


def loc_icon(kind, s=40, col=WHITE):
    k = ("li", kind, s, col)
    if k in _c: return _c[k]
    def fn(d, ss):
        S = lambda *v: [x * s / 40 * ss for x in v]
        c = col + (255,)
        if kind == 0:
            d.rectangle(S(6, 12, 34, 38), fill=c); d.rectangle(S(17, 16, 23, 30), fill=(0, 0, 0, 0)); d.rectangle(S(13, 20, 27, 26), fill=(0, 0, 0, 0))
        elif kind == 1:
            d.polygon(S(20, 3, 38, 19, 2, 19), fill=c); d.rectangle(S(7, 18, 33, 38), fill=c); d.rectangle(S(17, 26, 23, 38), fill=(0, 0, 0, 0))
        elif kind == 2:
            d.rounded_rectangle(S(4, 12, 36, 38), radius=5 * s / 40 * ss, fill=c); d.rounded_rectangle(S(13, 4, 27, 14), radius=3 * s / 40 * ss, outline=c, width=int(4 * s / 40 * ss))
            d.rectangle(S(4, 22, 36, 25), fill=(0, 0, 0, 0))
        else:
            d.ellipse(S(8, 2, 32, 26), fill=c); d.polygon(S(10, 19, 30, 19, 20, 38), fill=c); d.ellipse(S(15, 9, 25, 19), fill=(0, 0, 0, 0))
    _c[k] = _patch(s, s, fn)
    return _c[k]


CW_, CH_ = 800, 960


def call_card(t):
    """Generic video-consultation card (no specific app UI)."""
    if "callbase" not in _c:
        card = rrect(CW_, CH_, 54, (12, 22, 38, 255), outline=(255, 255, 255, 50), ow=2, shadow=44, shadow_a=200)
        p = (card.width - CW_) // 2
        g = np.linspace(0, 1, CH_ - 40)[:, None, None]
        arr = np.array((40, 120, 170))[None, None] * (1 - g) + np.array((10, 40, 70))[None, None] * g
        arr = np.repeat(arr, CW_ - 40, 1).astype(np.uint8)
        tile = Image.fromarray(arr).convert("RGBA")
        def room(d, ss):
            S = lambda *v: [x * ss for x in v]
            d.rectangle(S(470, 120, 700, 420), fill=(150, 205, 235, 255))                 # window
            d.rectangle(S(470, 120, 700, 420), outline=(225, 240, 250, 255), width=10 * ss)
            d.line(S(585, 120, 585, 420), fill=(225, 240, 250, 255), width=8 * ss)
            d.rectangle(S(60, 330, 200, 760), fill=(30, 90, 130, 255))                    # shelf
            for k in range(3): d.rectangle(S(75, 360 + 120 * k, 185, 372 + 120 * k), fill=(60, 130, 170, 255))
            d.rectangle(S(85, 300, 125, 360), fill=(250, 200, 120, 255)); d.rectangle(S(135, 318, 170, 360), fill=(240, 120, 100, 255))
            d.ellipse(S(285, 230, 495, 470), fill=(52, 36, 30, 255))                      # hair
            d.rectangle(S(285, 350, 495, 560), fill=(52, 36, 30, 255))
            d.rounded_rectangle(S(345, 430, 435, 560), radius=20 * ss, fill=(214, 168, 135, 255))   # neck
            d.ellipse(S(305, 255, 475, 455), fill=(228, 184, 150, 255))                   # face
            d.pieslice(S(305, 220, 480, 360), 180, 360, fill=(52, 36, 30, 255))           # fringe
            d.pieslice(S(170, 520, 610, 960), 180, 360, fill=(236, 120, 110, 255))        # top
            d.rectangle(S(170, 739, 610, 960), fill=(236, 120, 110, 255))
            d.polygon(S(345, 528, 435, 528, 390, 600), fill=(214, 168, 135, 255))
        tile.alpha_composite(_patch(CW_ - 40, CH_ - 40, room))
        m = _patch(CW_ - 40, CH_ - 40, lambda d, ss: d.rounded_rectangle([0, 0, (CW_ - 40) * ss - 1, (CH_ - 40) * ss - 1], radius=40 * ss, fill=(255, 255, 255, 255)))
        tile.putalpha(m.split()[3])
        card.alpha_composite(tile, (p + 20, p + 20))
        nm = pill("Sofía L. · Paciente", 26, (8, 18, 32, 190), WHITE, pad=(22, 12), weight="SemiBold")
        card.alpha_composite(nm, (p + 50, p + CH_ - 250))
        pip = rrect(190, 250, 26, PRIMARY_DARK + (255,), outline=(255, 255, 255, 120), ow=3, shadow=16, shadow_a=150)
        pp = (pip.width - 190) // 2
        def doc(d, ss):
            S = lambda *v: [x * ss for x in v]
            d.pieslice(S(25, 140, 165, 280), 180, 360, fill=(250, 252, 255, 255))         # white coat
            d.rectangle(S(25, 209, 165, 260), fill=(250, 252, 255, 255))
            d.polygon(S(80, 142, 110, 142, 95, 185), fill=PRIMARY + (255,))                 # scrubs V
            d.arc(S(62, 150, 128, 230), 20, 160, fill=(40, 50, 70, 255), width=4 * ss)    # stethoscope
            d.ellipse(S(60, 55, 130, 130), fill=(196, 140, 105, 255))
            d.pieslice(S(58, 46, 132, 110), 180, 360, fill=(30, 26, 24, 255))
        pip.alpha_composite(_patch(190, 250, doc), (pp, pp))
        pip.alpha_composite(text("Tú", 22, WHITE, "SemiBold"), (pp + 16, pp + 210))
        _c["pip"] = pip
        _c["callbase"] = card
    return _c["callbase"], _c["pip"]


def loc_chip(k):
    """Location chip k, built on demand (render workers start mid-scene, so never rely on an earlier frame's cache)."""
    key = ("loc", k)
    if key not in _c:
        lab, kind = LOCS[k]; last = k == len(LOCS) - 1
        tl = text(lab, 46, INK if last else WHITE, "Bold")
        wd = tl.width + 130
        bg = rrect(wd, 96, 48, (ACCENT if last else PRIMARY) + (255,), shadow=20, shadow_a=150)
        p = (bg.width - wd) // 2
        bg.alpha_composite(loc_icon(kind, 44, INK if last else WHITE), (p + 34, p + 26))
        bg.alpha_composite(tl, (p + 94, int(p + 48 - tl.height / 2)))
        _c[key] = bg
    return _c[key]


def sc_call(t):
    F = Frame(ink_bg(t + 11, glows=((540, 900), (150, 1600))))
    particles(F, t + 11, n=22)
    w = lambda wd: LW("call", "p6", wd)
    flips = [w("Atiende") - 0.1, w("desde") - 0.08, w("donde") - 0.08, w("estés") - 0.08]
    card, pip = call_card(t)
    cs, ca = pop(t, 0.0, 0.55, 1.6)
    cy = 905 + idle(t, 6, 3.2)
    F.put(mk(card, 540, cy), s=0.92 + 0.08 * cs, a=ca)
    x0, y0 = 540 - CW_ / 2, cy - CH_ / 2
    # live audio bars on the patient tile
    for i in range(5):
        hgt = 12 + 34 * abs(math.sin(t * 7 + i * 1.1)) * (0.5 + 0.5 * math.sin(t * 3 + i))
        F.put(mk(_patch(12, hgt, lambda d, ss, h=hgt: d.rounded_rectangle([0, 0, 12 * ss, h * ss], radius=6 * ss, fill=ACCENT + (255,))), x0 + 80 + i * 20, y0 + CH_ - 300), a=ca)
    F.put(mk(pip, x0 + CW_ - 135, y0 + CH_ - 330), a=ca, dy=12 * (1 - e_out(prog(t, 0.25, 0.4))))
    # top bar: live dot + timer + modality badge
    disc(F, x0 + 62, y0 + 70, 9, EMER, ca * (0.6 + 0.4 * math.sin(t * 6)))
    F.put(mk(text("En consulta", 26, WHITE, "SemiBold"), x0 + 150, y0 + 70), a=ca)
    secs = int(t) + 252
    F.put(mk(text(f"{secs // 60:02d}:{secs % 60:02d}", 26, (210, 225, 240), "Medium", "mono"), x0 + 290, y0 + 70), a=ca)
    if "badge" not in _c:
        b = rrect(230, 52, 26, (255, 255, 255, 235))
        bp = (b.width - 230) // 2
        b.alpha_composite(video_glyph(28, PRIMARY), (bp + 18, bp + 12))
        b.alpha_composite(text("Telemedicina", 24, PRIMARY_DARK, "SemiBold"), (bp + 56, bp + 10))
        _c["badge"] = b
    F.put(mk(_c["badge"], x0 + CW_ - 160, y0 + 70), a=ca)
    # controls
    for i, col in enumerate([(255, 255, 255), (255, 255, 255), RED]):
        disc(F, 540 - 120 + i * 120, y0 + CH_ - 90, 42, col, ca * (0.22 if i < 2 else 1))
    gl = [lambda d, ss: (d.rounded_rectangle([14 * ss, 4 * ss, 26 * ss, 26 * ss], radius=6 * ss, fill=(255, 255, 255, 255)), d.arc([8 * ss, 10 * ss, 32 * ss, 32 * ss], 0, 180, fill=(255, 255, 255, 255), width=3 * ss), d.line([20 * ss, 32 * ss, 20 * ss, 38 * ss], fill=(255, 255, 255, 255), width=3 * ss)),
          None, lambda d, ss: d.rounded_rectangle([4 * ss, 14 * ss, 36 * ss, 26 * ss], radius=6 * ss, fill=(255, 255, 255, 255))]
    for i, g in enumerate(gl):
        im = video_glyph(40) if g is None else _patch(40, 40, g)
        F.put(mk(im, 540 - 120 + i * 120, y0 + CH_ - 90), a=ca)
    # location chip that flips through places
    k = max([i for i, ft in enumerate(flips) if t >= ft] or [0])
    ft = flips[k]
    fp = prog(t, ft, 0.22)
    lab, kind = LOCS[k]
    last = k == len(LOCS) - 1
    chip = loc_chip(k)
    sy = 330
    if k > 0 and fp < 1:     # vertical flip: old chip squashes out, new one in
        pk = ("loc", k - 1)
        if fp < 0.5:
            sq = 1 - e_in(fp * 2)
            oc = loc_chip(k - 1)
            old = oc.resize((oc.width, max(1, int(oc.height * sq))))
            F.put(mk(old, 540, sy - (1 - sq) * 30))
        else:
            sq = e_out((fp - 0.5) * 2)
            F.put(mk(chip.resize((chip.width, max(1, int(chip.height * sq)))), 540, sy + (1 - sq) * 30))
    else:
        a0 = clamp((t - flips[0]) / 0.2)
        F.put(mk(chip, 540, sy), s=(0.9 + 0.1 * e_back(a0)) * (pulse(t, ft, 0.35, 0.12) if last else 1), a=a0)
    if last:
        burst(F, 540, sy, t, ft + 0.05, n=12, dist=320, r=18, seed=9)
        sheen(F, mk(chip, 540, sy), prog(t, ft + 0.2, 0.6), strength=0.6)
    return rgb(F)


# ================================================================ 6. CTA: pin network + sign-up
NET = [(150, 520), (930, 470), (120, 1180), (960, 1120), (300, 1650), (800, 1640), (540, 260)]
EDGES = [(0, 6), (6, 1), (0, 2), (1, 3), (2, 4), (3, 5), (4, 5), (0, 3), (1, 2)]


def sc_cta(t):
    F = Frame(ink_bg(t + 13, glows=((540, 900), (900, 1700))))
    particles(F, t + 13, n=24)
    w = lambda wd: LW("cta", "p7", wd)
    # background network of pins connecting (faint)
    for k, (a, b) in enumerate(EDGES):
        u = e_out(prog(t, 0.2 + 0.12 * k, 0.8))
        if u <= 0: continue
        (xa, ya), (xb, yb) = NET[a], NET[b]
        n = int(math.dist(NET[a], NET[b]) / 26)
        for i in range(int(n * u)):
            s = i / n
            disc(F, lerp(xa, xb, s), lerp(ya, yb, s), 3, ACCENT, 0.28)
    for k, (x, y) in enumerate(NET):
        sc, al = pop(t, 0.1 + 0.08 * k, 0.45)
        F.put(mk(pin_glyph(40, PRIMARY_LIGHT), x, y - 28 + idle(t, 5, 3, k)), s=sc, a=al * 0.75, anchor=(x, y))
    q = lambda d0, d=0.45: prog(t, d0, d)
    draw_logo(F, 540, 560, 130, t, t0=0.0)
    l1 = text("Crea tu cuenta", 104, WHITE, "SemiBold", "display"); l2 = text("de médico.", 104, ACCENT, "SemiBold", "display")
    p = q(w("Crea") - 0.1); F.put(mk(l1, 540, 790), dy=40 * (1 - e_out(p)), a=clamp(p * 2.5))
    p = q(w("médico") - 0.15); F.put(mk(l2, 540, 920), dy=40 * (1 - e_out(p)), a=clamp(p * 2.5))
    url = text("nova.example", 128, WHITE, "Bold")
    s, a = pop(t, w("Nova") - 0.1, 0.5, 1.8)
    U = mk(url, 540, 1120)
    F.put(U, s=s * pulse(t, w("ene"), 0.4, 0.05), a=a)
    sheen(F, U, prog(t, w("ene") + 0.1, 0.7), strength=0.7)
    btn = pill("Registrarme como médico  →", 44, ACCENT, INK, pad=(52, 26), weight="SemiBold")
    s2, a2 = pop(t, w("punto"), 0.5)
    tap = w("ene") + 0.45
    F.put(mk(btn, 540, 1320), s=s2 * (1 - 0.06 * math.sin(math.pi * prog(t, tap, 0.2))) * pulse(t, tap + 0.9, 0.45, 0.05), a=a2)
    ripple(F, 540, 1320, t, tap, color=WHITE, rmax=260, width=8, dur=0.8)
    lab = text("TELEMEDICINA · PRESENCIAL · A DOMICILIO", 26, (190, 210, 230), "Medium", "mono", track=4)
    F.put(mk(lab, 540, 1460), a=q(w("punto") + 0.2) * 0.9)
    return rgb(F)


FN = {"hook": sc_hook, "logo": sc_logo, "lap": sc_lap, "book": sc_book, "call": sc_call, "cta": sc_cta}

# ================================================================ captions
CAPS = [("p1", [("TU", 0), ("CONSULTORIO...", 1)]),
        ("p2", [("YA", 0), ("NO", 1), ("TIENE", 2), ("PAREDES", 3)]),
        ("p4", [("ABRE", 0), ("HORARIOS", 1)]), ("p4", [("DE", 2), ("TELEMEDICINA", 3)]),
        ("p5", [("Y", 0), ("TUS", 1), ("PACIENTES", 2)]), ("p5", [("AGENDAN", 3), ("SU", 4), ("CONSULTA", 5)]),
        ("p5", [("A", 6), ("DISTANCIA", 7)]),
        ("p6", [("ATIENDE", 0), ("DESDE", 1)]), ("p6", [("DONDE", 2), ("ESTÉS", 3)])]
CAP = Captions(TL, CAPS, cuts=(ST["logo"], ST["cta"]))
frame_at = compose(TL, FN, TRANS)


def render_t(t):
    a = frame_at(t)
    if CAPTIONS: a = CAP.draw(a, t)
    return fade_out(a, t, END)


if __name__ == "__main__":
    if os.environ.get("DUMP"): TL.dump(); print("END", END, ST)
    cli(render_t, END, TL)
