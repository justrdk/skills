"""Reference video 1: a 44 s campaign (the quality bar). Booking product for doctors, fictional brand "Nova".

Arc: hook (phone flooded with messages) -> payoff (agenda fills itself) -> logo -> how it works (link ->
customer books) -> three options as a card deck -> product on a 3D laptop -> brand line -> CTA.
Copy techniques and pacing, not the idea. Preview without TTS: standin.py, then stills or full.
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
PL = {"p1": 0.0, "p2": 1.35, "p3": 5.25, "p4": 7.25, "p5": 8.85, "p6": 14.75, "p7": 16.45, "p8": 17.75,
      "p9": 19.15, "p10": 21.5, "p11": 26.5, "p12": 32.95, "p13": 36.55}
SCN = [("hook", 0.0), ("fill", 5.2), ("logo", 7.2), ("link", 8.75), ("modes", 14.65), ("lap", 21.4),
       ("brand", 32.85), ("cta", 36.45)]
END = 44.0
TRANS = {"fill": ("fade", .12), "logo": ("flash", .2), "link": ("zoom", .22), "modes": ("push_left", .25),
         "lap": ("fade", .25), "brand": ("zoomout", .3), "cta": ("push_up", .25)}
TL = Timeline(PL, SCN, END)
GW, GE, LW, ST, NX = TL.GW, TL.GE, TL.LW, TL.ST, TL.NX


# ================================================================ 1. HOOK: phone flooded with messages
MSGS = [("Paciente nuevo", "Buenas doctor, ¿tiene espacio mañana?"), ("Sra. Carmen", "¿Cuánto cuesta la consulta?"),
        ("Luis R.", "¿Atiende los sábados?"), ("Mamá de Sofía", "¿Me puede ver por videollamada?"),
        ("Don Roberto", "¿Hace visitas a domicilio?"), ("Ana M.", "Doctora, necesito reprogramar"),
        ("Número nuevo", "¿A qué hora abre la clínica?"), ("Paciente", "¿Sigue libre lo de las 3 pm?"),
        ("Karla P.", "¿Puedo llevar a mi hijo también?"), ("Jorge Z.", "¿Me confirma la cita de mañana?"),
        ("Lucía M.", "¿Recibe pacientes nuevos?"), ("Pedro A.", "Disculpe, ¿dónde queda la clínica?"),
        ("Marco F.", "¿Tiene algo para hoy?"), ("Elena R.", "¿Cuánto dura la consulta?"),
        ("Héctor P.", "Buenas tardes, ¿hay cupo?"), ("Sofía L.", "¿Atiende por la tarde?"),
        ("Rosa G.", "¿Puedo cambiar mi cita?"), ("Daniel C.", "¿Tiene espacio el viernes?"),
        ("Nora V.", "¿Cuál es el precio?"), ("Iván T.", "Doctor, ¿me puede atender?")]
ARR = [0.55, 1.15, 1.8, 2.3, 2.7, 3.05, 3.35, 3.6, 3.82, 4.02, 4.2, 4.36, 4.5, 4.62, 4.73, 4.83, 4.92, 5.0, 5.07, 5.13]
PHW, PHH = 640, 1180
PH_CY = 860

_c = {}
def phone_img():
    if "phone" not in _c:
        body = rrect(PHW, PHH, 96, (16, 20, 28), outline=(70, 82, 100, 255), ow=3, shadow=40, shadow_a=200)
        sw, sh = PHW - 40, PHH - 40
        g = np.linspace(0, 1, sh)[:, None, None]
        arr = np.array(PRIMARY_DEEP)[None, None] * (1 - g) + np.array((5, 12, 22))[None, None] * g
        arr = np.repeat(arr, sw, 1).astype(np.float32)
        yy, xx = np.mgrid[0:sh, 0:sw].astype(np.float32)
        d = np.sqrt((xx - sw * 0.3) ** 2 + (yy - sh * 0.25) ** 2) / 700
        arr += (np.clip(1 - d, 0, 1) ** 2 * 0.5)[..., None] * np.array(PRIMARY, np.float32)
        scr = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8)).convert("RGBA")
        m = _patch(sw, sh, lambda dd, ss: dd.rounded_rectangle([0, 0, sw * ss - 1, sh * ss - 1], radius=76 * ss, fill=(255, 255, 255, 255)))
        scr.putalpha(m.split()[3])
        pad = (body.width - PHW) // 2
        body.alpha_composite(scr, (pad + 20, pad + 20))
        isl = rrect(170, 44, 22, (0, 0, 0, 255))
        body.alpha_composite(isl, (int(body.width / 2 - isl.width / 2), pad + 36))
        _c["phone"] = body
    return _c["phone"]


def notif_img(title, body, small=False):
    k = ("n", title, body)
    if k not in _c:
        w, h = 572, 132
        card = rrect(w, h, 34, (255, 255, 255, 44), outline=(255, 255, 255, 40), ow=2)
        pad = (card.width - w) // 2
        ic = rrect(72, 72, 18, None, grad=(PRIMARY_LIGHT, PRIMARY_DARK))
        g = _patch(72, 72, lambda d, ss: (d.rounded_rectangle([18 * ss, 20 * ss, 54 * ss, 46 * ss], radius=10 * ss, fill=(255, 255, 255, 255)),
                                         d.polygon([(26 * ss, 44 * ss), (24 * ss, 56 * ss), (36 * ss, 45 * ss)], fill=(255, 255, 255, 255))))
        ic.alpha_composite(g, ((ic.width - 72) // 2, (ic.height - 72) // 2))
        card.alpha_composite(ic, (pad + 22 - (ic.width - 72) // 2, pad + 30 - (ic.height - 72) // 2))
        card.alpha_composite(text(title, 29, WHITE, "SemiBold"), (pad + 112, pad + 22))
        card.alpha_composite(text(body, 27, (226, 234, 244), "Regular"), (pad + 112, pad + 66))
        tt = text("ahora", 22, (170, 185, 205), "Regular")
        card.alpha_composite(tt, (pad + w - 30 - tt.width, pad + 24))
        _c[k] = card
    return _c[k]


def sc_hook(t):
    F = Frame(ink_bg(t, glows=((540, 760), (200, 1600))))
    particles(F, t, n=18, alpha=(0.12, 0.35))
    wake = clamp((t - 0.05) / 0.35)
    # vibration
    vib = 0
    for a in ARR:
        if 0 <= t - a < 0.18: vib += 7 * math.sin(2 * math.pi * 38 * t) * (1 - (t - a) / 0.18)
    cam = 1 + 0.06 * clamp(t / 5.2)
    ph = mk(phone_img(), 540 + vib, PH_CY)
    F.put(ph, a=0.35 + 0.65 * wake)
    top = PH_CY - PHH / 2
    # lock screen clock
    clk = text("7:42", 170, WHITE, "Light")
    F.put(mk(clk, 540 + vib, top + 230), a=wake)
    dt = text("lunes, 14 de diciembre", 34, (220, 230, 242), "Medium")
    F.put(mk(dt, 540 + vib, top + 110), a=wake * 0.9)
    # notifications (newest on top)
    arrived = [k for k, a in enumerate(ARR) if t >= a]
    for k in arrived:
        a0 = ARR[k]
        rank = sum(e_out(prog(t, ARR[j], 0.22)) for j in range(k + 1, len(ARR)))
        if rank > 7.5: continue
        y = top + 420 + (150 * rank if rank < 4 else 600 + 24 * (rank - 4))
        sc = 1.0 if rank < 4 else 1 - 0.045 * (rank - 4)
        al = 1.0 if rank < 4 else max(0, 1 - 0.28 * (rank - 4))
        pin = prog(t, a0, 0.25)
        img = notif_img(*MSGS[k])
        F.put(mk(img, 540 + vib, y), dy=-50 * (1 - e_out(pin)), s=sc * (0.92 + 0.08 * e_out(pin)), a=al * clamp(pin * 3) * wake)
    # unread badge
    n = len(arrived)
    if n:
        cnt = [0, 3, 6, 9, 12, 15, 18, 21, 24, 27, 31, 35, 39, 43, 47, 52, 57, 63, 69, 76, 84][n]
        b = pill(f"{cnt}", 38, RED, WHITE, pad=(22, 10), weight="Bold")
        F.put(mk(b, 540 + PHW / 2 - 30 + vib, top + 10), s=pulse(t, ARR[n - 1], 0.18, 0.18))
    im = np.asarray(F.im.convert("RGB"))
    return zoom_arr(im, cam, 540, PH_CY)


# ================================================================ 2. FILL: the agenda fills itself
CAL_W, CAL_H = 900, 980
DAYS = ["Lun", "Mar", "Mié", "Jue", "Vie"]
def cal_card():
    if "cal" not in _c:
        card = rrect(CAL_W, CAL_H, 46, (255, 255, 255, 20), outline=(255, 255, 255, 46), ow=2, shadow=40, shadow_a=170)
        p = (card.width - CAL_W) // 2
        card.alpha_composite(text("Tu agenda", 64, WHITE, "SemiBold", "display"), (p + 56, p + 44))
        card.alpha_composite(text("Esta semana", 30, SL400, "Medium"), (p + 60, p + 140))
        gx0, gy0 = p + 130, p + 250
        cw, rh = (CAL_W - 170) / 5, 86
        d = ImageDraw.Draw(card)
        for i, dname in enumerate(DAYS):
            tl = text(dname, 28, SL400, "SemiBold")
            card.alpha_composite(tl, (int(gx0 + cw * i + cw / 2 - tl.width / 2), int(gy0 - 56)))
        for r in range(9):
            y = gy0 + r * rh
            d.line([(gx0, y), (gx0 + cw * 5, y)], fill=(255, 255, 255, 26), width=2)
            if r < 8:
                tl = text(f"{8 + r}:00", 24, (120, 138, 160), "Medium")
                card.alpha_composite(tl, (int(gx0 - 20 - tl.width), int(y + 8)))
        for i in range(6):
            x = gx0 + cw * i
            d.line([(x, gy0), (x, gy0 + rh * 8)], fill=(255, 255, 255, 18), width=2)
        _c["cal"] = card
        _c["calgeo"] = (p, gx0, gy0, cw, rh)
    return _c["cal"], _c["calgeo"]

rnd = random.Random(5)
CELLS = rnd.sample([(c, r) for c in range(5) for r in range(8)], 26)
CHIP_T = [0.45 + 1.35 * (1 - (1 - k / 25) ** 1.6) for k in range(26)]
def chip_img(kind, w, h):
    k = ("chip", kind, int(w), int(h))
    if k not in _c:
        col, bar = {0: (PRIMARY, ACCENT), 1: ((180, 120, 20), AMBER100), 2: ((8, 140, 100), (190, 245, 225))}[kind]
        im = rrect(w, h, 14, col + (255,))
        p = (im.width - w) // 2
        d = ImageDraw.Draw(im)
        d.rounded_rectangle([p + 12, p + 14, p + 12 + w * 0.55, p + 24], radius=5, fill=bar + (255,))
        d.rounded_rectangle([p + 12, p + 34, p + 12 + w * 0.35, p + 42], radius=4, fill=bar + (150,))
        _c[k] = im
    return _c[k]


def sc_fill(t):
    F = Frame(ink_bg(t + 5, glows=((540, 900), (900, 1600))))
    particles(F, t + 5, n=18, alpha=(0.12, 0.35))
    card, (p, gx0, gy0, cw, rh) = cal_card()
    s, a = pop(t, 0.12, 0.5, 1.6)
    cx, cy = 540, 900
    ox, oy = cx - card.width / 2, cy - card.height / 2
    F.put(mk(card, cx, cy), s=s, a=a)
    # imploding notifications (first 0.35s)
    for k in range(8):
        pp = prog(t, 0.0, 0.32)
        if pp >= 1: break
        ang = k / 8 * 2 * math.pi
        r = 520 * (1 - e_in(pp))
        F.put(mk(notif_img(*MSGS[k]), cx + math.cos(ang) * r, cy + math.sin(ang) * r * 1.4), s=0.7 * (1 - pp) + 0.05, rot=pp * 120, a=1 - pp)
    if t < 0.45: ring(F, cx, cy, 40 + 600 * e_out(prog(t, 0.25, 0.4)), 10, ACCENT, 1 - prog(t, 0.25, 0.4))
    if a > 0.5:
        n = 0
        for k, ((c, r), tc) in enumerate(zip(CELLS, CHIP_T)):
            sp, ap = pop(t, tc, 0.32, 2.6)
            if ap <= 0: continue
            n += 1
            kind = 1 if k % 5 == 2 else (2 if k % 7 == 3 else 0)
            w, h = cw - 12, rh - 12
            x = ox + gx0 + c * cw + cw / 2; y = oy + gy0 + r * rh + rh / 2
            F.put(mk(chip_img(kind, w, h), x, y), s=sp, a=ap)
            if t - tc < 0.3: sparkle(F, x + w / 2 - 6, y - h / 2 + 6, 16 * (1 - (t - tc) / 0.3), ACCENT, 1 - (t - tc) / 0.3)
        cnt = pill(f"+{n} citas", 34, ACCENT, INK, pad=(26, 12), weight="Bold")
        F.put(mk(cnt, ox + p + CAL_W - 140, oy + p + 90), s=pulse(t, CHIP_T[min(n, 25)], 0.15, 0.1) if n else 1, a=clamp((t - 0.45) / 0.2))
    return np.asarray(F.im.convert("RGB"))


# ================================================================ 3. LOGO
def sc_logo(t):
    F = Frame(ink_bg(t + 8, glows=((540, 860), (150, 1700))))
    particles(F, t + 8, n=22)
    tw = LW("logo", "p4", 2) - 0.08
    # halo
    hp = clamp((t - 0.1) / 0.5)
    if hp > 0:
        halo = _c.get("halo")
        if halo is None:
            halo = Image.new("RGBA", (900, 900), (0, 0, 0, 0))
            ImageDraw.Draw(halo).ellipse([250, 250, 650, 650], fill=PRIMARY_LIGHT + (110,))
            halo = halo.filter(ImageFilter.GaussianBlur(110)); _c["halo"] = halo
        F.put(mk(halo, 540, 860), a=hp * (0.8 + 0.2 * math.sin(t * 3)))
    draw_logo(F, 540, 860, 230, t, t0=tw - 0.25)
    burst(F, 540, 860, t, tw + 0.25, n=12, dist=460, r=22, seed=3)
    rp = prog(t, tw + 0.2, 0.8)
    if 0 < rp < 1: ring(F, 540, 860, 160 + 600 * e_out(rp), 5, ACCENT, (1 - rp) * 0.7)
    lab = text("PARA MÉDICOS", 34, ACCENT, "Medium", "mono", track=10)
    lp_ = prog(t, tw + 0.35, 0.5)
    F.put(mk(lab, 540, 1040), a=lp_, dy=20 * (1 - e_out(lp_)))
    return np.asarray(F.im.convert("RGB"))


# ================================================================ 4. LINK: share -> patients book -> request arrives
PRW, PRH = 520, 980
def profile_page():
    """Public doctor profile (light theme) rendered as the phone's screen."""
    if "prof" in _c: return _c["prof"]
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
    d.ellipse([(sw / 2 - 58) * ss, 128 * ss, (sw / 2 + 58) * ss, 244 * ss], fill=TINT + (255,))
    T(sw / 2, 186, 40, "ER", PRIMARY, "SemiBold", "ui", "mm")
    T(sw / 2, 284, 36, "Dra. Elena Ruiz", INK, "SemiBold", "display", "mm")
    T(sw / 2, 326, 21, "Pediatría · Tegucigalpa", SL500, "Medium", "ui", "mm")
    chips = ["Presencial", "Telemedicina", "A domicilio"]
    xs = [32, 176, 334]; ws = [130, 144, 128]
    for x, w, c in zip(xs, ws, chips):
        R(x, 356, x + w, 392, 18, fill=TINT + (255,))
        T(x + w / 2, 374, 17, c, PRIMARY_DARK, "SemiBold", "ui", "mm")
    R(20, 414, sw - 20, 520, 22, fill=(255, 255, 255, 255), outline=SL200 + (255,))
    T(42, 436, 22, "Clínica Central", INK, "SemiBold")
    T(42, 474, 19, "Consulta pediátrica", SL500, "Medium")
    T(sw - 42, 474, 21, "L 900", INK, "Bold", "ui", "ra")
    days = [("Lun", "12"), ("Mar", "13"), ("Mié", "14"), ("Jue", "15"), ("Vie", "16")]
    dw = (sw - 40 - 4 * 10) / 5
    for i, (a, b) in enumerate(days):
        x = 20 + i * (dw + 10)
        sel = i == 3
        R(x, 544, x + dw, 618, 16, fill=(INK if sel else (255, 255, 255)) + (255,), outline=None if sel else SL200 + (255,))
        T(x + dw / 2, 566, 16, a, (SL200 if sel else SL500), "Medium", "ui", "mm")
        T(x + dw / 2, 594, 24, b, (WHITE if sel else INK), "SemiBold", "ui", "mm")
    slots = ["08:00", "08:30", "09:00", "10:00", "10:30", "11:00"]
    sw3 = (sw - 40 - 2 * 12) / 3
    geo = {}
    for i, s_ in enumerate(slots):
        x = 20 + (i % 3) * (sw3 + 12); y = 642 + (i // 3) * 62
        R(x, y, x + sw3, y + 50, 14, fill=(255, 255, 255, 255), outline=SL200 + (255,))
        T(x + sw3 / 2, y + 25, 20, s_, INK, "Medium", "ui", "mm")
        geo[s_] = (x, y, x + sw3, y + 50)
    R(20, 790, sw - 20, 856, 18, fill=PRIMARY + (255,))
    T(sw / 2, 823, 25, "Agendar cita", WHITE, "SemiBold", "ui", "mm")
    geo["btn"] = (20, 790, sw - 20, 856)
    page = im.resize((sw, sh), Image.LANCZOS)
    m = _patch(sw, sh, lambda dd, s2: dd.rounded_rectangle([0, 0, sw * s2 - 1, sh * s2 - 1], radius=64 * s2, fill=(255, 255, 255, 255)))
    page.putalpha(m.split()[3])
    body = rrect(PRW, PRH, 82, (16, 20, 28), outline=(70, 82, 100, 255), ow=3, shadow=40, shadow_a=200)
    pad = (body.width - PRW) // 2
    body.alpha_composite(page, (pad + 18, pad + 18))
    isl = rrect(140, 38, 19, (0, 0, 0, 255))
    body.alpha_composite(isl, (int(body.width / 2 - isl.width / 2), pad + 30))
    _c["prof"] = (body, geo, pad + 18)
    return _c["prof"]


def app_card(kind):
    k = ("app", kind)
    if k not in _c:
        w, h = 430, 176
        card = rrect(w, h, 36, (255, 255, 255, 30), outline=(255, 255, 255, 50), ow=2, shadow=24, shadow_a=150)
        p = (card.width - w) // 2
        ic = rrect(88, 88, 24, None, grad=(PRIMARY_LIGHT, PRIMARY_DARK))
        ip = (ic.width - 88) // 2
        def glyph(d, ss):
            if kind == 0:  # camera glyph
                d.rounded_rectangle([20 * ss, 20 * ss, 68 * ss, 68 * ss], radius=14 * ss, outline=(255, 255, 255, 255), width=5 * ss)
                d.ellipse([33 * ss, 33 * ss, 55 * ss, 55 * ss], outline=(255, 255, 255, 255), width=5 * ss)
                d.ellipse([57 * ss, 26 * ss, 63 * ss, 32 * ss], fill=(255, 255, 255, 255))
            else:  # chat glyph
                d.ellipse([18 * ss, 18 * ss, 70 * ss, 66 * ss], outline=(255, 255, 255, 255), width=5 * ss)
                d.polygon([(24 * ss, 58 * ss), (18 * ss, 72 * ss), (36 * ss, 64 * ss)], fill=(255, 255, 255, 255))
        ic.alpha_composite(_patch(88, 88, glyph), (ip, ip))
        card.alpha_composite(ic, (p + 26 - ip, p + 44 - ip))
        card.alpha_composite(text(["Instagram", "WhatsApp"][kind], 38, WHITE, "SemiBold"), (p + 132, p + 44))
        card.alpha_composite(text(["Link en tu bio", "Envíalo a tus pacientes"][kind], 24, (200, 215, 232), "Regular"), (p + 134, p + 100))
        _c[k] = card
    return _c[k]


def request_card():
    if "req" not in _c:
        w, h = 560, 210
        card = rrect(w, h, 34, (255, 255, 255, 255), shadow=30, shadow_a=170)
        p = (card.width - w) // 2
        d = ImageDraw.Draw(card)
        d.ellipse([p + 26, p + 26, p + 74, p + 74], fill=INK + (255,))
        card.alpha_composite(_patch(48, 48, lambda dd, ss: (dd.pieslice([12 * ss, 10 * ss, 36 * ss, 38 * ss], 180, 360, fill=(255, 255, 255, 255)),
                                                            dd.rectangle([12 * ss, 23 * ss, 36 * ss, 32 * ss], fill=(255, 255, 255, 255)),
                                                            dd.ellipse([21 * ss, 33 * ss, 27 * ss, 39 * ss], fill=(255, 255, 255, 255)))), (p + 26, p + 26))
        card.alpha_composite(text("Portal médico", 24, SL500, "Medium"), (p + 90, p + 34))
        card.alpha_composite(text("Nueva solicitud de cita", 32, INK, "SemiBold"), (p + 28, p + 88))
        card.alpha_composite(text("Jue 15 · 09:00 · Presencial", 24, SL500, "Medium"), (p + 28, p + 134))
        b = pill("Confirmar", 24, PRIMARY, WHITE, pad=(24, 10), weight="SemiBold")
        card.alpha_composite(b, (p + w - b.width - 18, p + 122))
        _c["req"] = card
    return _c["req"]


def sc_link(t):
    F = Frame(ink_bg(t + 10, glows=((540, 700), (900, 1600))))
    particles(F, t + 10, n=20)
    w = lambda i: LW("link", "p5", i)
    tB = w(9) - 0.35                     # "pacientes": phase B
    pb = e_inout(prog(t, tB, 0.6))
    # label + link pill
    lab = text("Tu enlace público", 40, (200, 215, 232), "Medium")
    F.put(mk(lab, 540, 600), a=clamp((t - 0.05) / 0.3) * (1 - pb), dy=-40 * pb)
    pre = "nova.example/dr/"; name = "tu-nombre"
    tp = prog(t, w(1) - 0.1, 0.7)
    nch = int(len(name) * tp)
    lw_, lh_ = 860, 124
    if "linkbg" not in _c:
        _c["linkbg"] = rrect(lw_, lh_, 62, (255, 255, 255, 26), outline=ACCENT + (140,), ow=3, shadow=26, shadow_a=160)
    lb = _c["linkbg"].copy()
    t1 = text(pre, 46, WHITE, "Medium", "mono")
    t2 = text(name[:nch] if nch else " ", 46, ACCENT, "SemiBold", "mono")
    tot = t1.width + (text(name, 46, ACCENT, "SemiBold", "mono").width)
    x0 = (lb.width - tot) / 2
    lb.alpha_composite(t1, (int(x0), int((lb.height - t1.height) / 2)))
    if nch: lb.alpha_composite(t2, (int(x0 + t1.width - 6), int((lb.height - t2.height) / 2)))
    if (t * 2) % 1 < 0.6 and t > 0.2:
        cxp = x0 + t1.width - 6 + (t2.width if nch else 0) - 4
        ImageDraw.Draw(lb).rectangle([cxp, lb.height / 2 - 26, cxp + 4, lb.height / 2 + 26], fill=ACCENT + (255,))
    s, a = pop(t, 0.0, 0.5, 1.6)
    ly = lerp(740, 330, pb)
    F.put(mk(lb, 540, ly), s=s * lerp(1, 0.82, pb), a=a)
    # app cards
    for k, tw in enumerate([w(4) - 0.2, w(6) - 0.2]):
        p = prog(t, tw, 0.45)
        if p <= 0: continue
        cx = 300 if k == 0 else 780
        F.put(mk(app_card(k), cx, 980), dy=120 * (1 - e_back(p, 1.5)) + 500 * pb, a=clamp(p * 3) * (1 - pb))
        # ghost link flying into card
        gp = prog(t, tw + 0.15, 0.4)
        if 0 < gp < 1:
            F.put(mk(lb, lerp(540, cx, e_inout(gp)), lerp(740, 980, e_inout(gp))), s=lerp(0.6, 0.15, gp), a=1 - gp)
        ok = prog(t, tw + 0.5, 0.3)
        if ok > 0 and pb < 1:
            disc(F, cx + 175, 980 - 50 + 500 * pb, 24 * e_back(ok, 2), EMER, 1 - pb)
            F.put(mk(check_mark(30, WHITE), cx + 175, 980 - 50 + 500 * pb), a=ok * (1 - pb))
    # phase B: phone with public profile
    if t > tB:
        body, geo, off = profile_page()
        pp = prog(t, tB + 0.1, 0.7)
        pcx, pcy = 540, 960
        pdy = 1100 * (1 - e_back(pp, 1.1)) + idle(t, 6, 3.5)
        F.put(mk(body, pcx, pcy), dy=pdy)
        ox = pcx - body.width / 2 + off; oy = pcy - body.height / 2 + off + pdy
        # tap 09:00
        tt = w(10) - 0.05
        x0, y0, x1, y1 = geo["09:00"]
        if t > tt:
            sel = rrect(x1 - x0, y1 - y0, 14, PRIMARY + (255,))
            selp = (sel.width - (x1 - x0)) // 2
            sel.alpha_composite(text("09:00", 20, WHITE, "SemiBold"), (int(selp + (x1 - x0) / 2 - text("09:00", 20, WHITE, "SemiBold").width / 2), int(selp + (y1 - y0) / 2 - 15)))
            F.put(mk(sel, ox + (x0 + x1) / 2, oy + (y0 + y1) / 2), s=pulse(t, tt, 0.25, 0.1))
        ripple(F, ox + (x0 + x1) / 2, oy + (y0 + y1) / 2, t, tt, rmax=70, width=5)
        tb2 = w(12) - 0.05
        bx0, by0, bx1, by1 = geo["btn"]
        ripple(F, ox + (bx0 + bx1) / 2, oy + (by0 + by1) / 2, t, tb2, rmax=120, width=6, color=ACCENT)
        # toast
        tp2 = prog(t, tb2 + 0.25, 0.35)
        if tp2 > 0:
            toast = pill("Solicitud enviada", 26, EMER, WHITE, pad=(28, 14), weight="SemiBold", icon="check")
            F.put(mk(toast, pcx, oy + 150), dy=-30 * (1 - e_out(tp2)), a=clamp(tp2 * 3))
        # doctor side: request arrives
        tr = w(13) - 0.25
        rp = prog(t, tr, 0.5)
        if rp > 0:
            rc = request_card()
            F.put(mk(rc, lerp(540, 600, e_out(rp)), lerp(1000, 610, e_out(rp))), s=lerp(0.4, 1.0, e_back(rp, 1.4)), a=clamp(rp * 3),
                  rot=lerp(-8, -3, e_out(rp)) + idle(t, 0.8, 3))
            if rp < 1: ring(F, 600, 610, 80 + 300 * rp, 6, ACCENT, 1 - rp)
    return np.asarray(F.im.convert("RGB"))


# ================================================================ 5. MODES: clinic / telemedicine / home visit
MW, MH = 880, 930
MCY = 960
def mode_card(k):
    key = ("mode", k)
    if key not in _c:
        grads = [(PRIMARY, PRIMARY_DEEP), (PRIMARY_DARK, (8, 22, 38)), (PRIMARY_DEEP, (4, 12, 24))]
        card = rrect(MW, MH, 56, None, grad=grads[k], outline=(255, 255, 255, 60), ow=2, shadow=44, shadow_a=200)
        p = (card.width - MW) // 2
        lab = ["PRESENCIAL", "TELEMEDICINA", "A DOMICILIO"][k]
        title = ["En tu clínica", "Por telemedicina", "En casa del paciente"][k]
        sub = ["En una o varias clínicas, con tu horario", "Consultas a distancia, con tu horario", "Visitas con tu propio horario y precio"][k]
        card.alpha_composite(text(lab, 30, ACCENT, "Medium", "mono", track=8), (p + 60, p + MH - 250))
        card.alpha_composite(text(title, 78 if k < 2 else 66, WHITE, "SemiBold", "display"), (p + 56, p + MH - 200))
        card.alpha_composite(text(sub, 30, (205, 220, 238), "Regular"), (p + 60, p + MH - 92))
        _c[key] = card
    return _c[key]


def draw_clinic(F, cx, cy, t, a):
    s = 1.0
    if a <= 0: return
    def fn(d, ss):
        def R(x0, y0, x1, y1, r, fill): d.rounded_rectangle([x0 * ss, y0 * ss, x1 * ss, y1 * ss], radius=r * ss, fill=fill)
        R(60, 160, 500, 470, 22, (238, 246, 252, 255))
        R(40, 140, 520, 196, 16, PRIMARY_DARK + (255,))
        for i in range(3):
            for j in range(2):
                x = 110 + i * 130; y = 230 + j * 100
                lit = 0.5 + 0.5 * math.sin(t * 2.2 + i * 1.3 + j * 2.1)
                col = tuple(int(lerp(c0, c1, lit)) for c0, c1 in zip((150, 190, 220), ACCENT))
                R(x, y, x + 80, y + 64, 10, col + (255,))
        R(240, 360, 320, 470, 10, PRIMARY + (255,))
        d.ellipse([300 * ss, 410 * ss, 310 * ss, 420 * ss], fill=(255, 255, 255, 255))
        d.rounded_rectangle([0, 470 * ss, 560 * ss, 484 * ss], radius=7 * ss, fill=(255, 255, 255, 60))
    im = _patch(560, 490, fn)
    F.put(mk(im, cx, cy + 40), a=a)
    # sign with cross (pulsing)
    sc = 1 + 0.06 * math.sin(t * 4)
    signim = _c.get("sign")
    if signim is None:
        signim = _patch(130, 130, lambda d, ss: (d.ellipse([0, 0, 130 * ss - 1, 130 * ss - 1], fill=(255, 255, 255, 255)),
                                                 d.rectangle([52 * ss, 28 * ss, 78 * ss, 102 * ss], fill=RED + (255,)),
                                                 d.rectangle([28 * ss, 52 * ss, 102 * ss, 78 * ss], fill=RED + (255,))))
        _c["sign"] = signim
    F.put(mk(signim, cx, cy - 200), s=sc, a=a)
    for k, (tx, ph) in enumerate([(-330, 0), (330, 1.5)]):
        tr = _patch(120, 220, lambda d, ss: (d.rectangle([54 * ss, 110 * ss, 66 * ss, 220 * ss], fill=(255, 255, 255, 120)),
                                             d.ellipse([0, 0, 120 * ss, 130 * ss], fill=(PRIMARY_LIGHT if k else ACCENT) + (230,))))
        F.put(mk(tr, cx + tx, cy + 150), rot=idle(t, 3, 2.5, ph), anchor=(cx + tx, cy + 260), a=a)


def draw_tele(F, cx, cy, t, a):
    if a <= 0: return
    win = _c.get("telewin")
    if win is None:
        win = rrect(600, 420, 34, (10, 18, 34, 255), outline=(255, 255, 255, 50), ow=2, shadow=20, shadow_a=150)
        p = (win.width - 600) // 2
        av = _patch(600, 420, lambda d, ss: (d.ellipse([240 * ss, 80 * ss, 360 * ss, 200 * ss], fill=ACCENT + (255,)),
                                             d.pieslice([170 * ss, 210 * ss, 430 * ss, 470 * ss], 180, 360, fill=ACCENT + (255,)),
                                             d.rectangle([280 * ss, 214 * ss, 320 * ss, 250 * ss], fill=(10, 18, 34, 255)),
                                             d.ellipse([288 * ss, 236 * ss, 312 * ss, 260 * ss], fill=PRIMARY_LIGHT + (255,))))
        win.alpha_composite(av, (p, p))
        pip = rrect(150, 190, 20, PRIMARY_DARK + (255,), outline=(255, 255, 255, 90), ow=2)
        pp = (pip.width - 150) // 2
        pip.alpha_composite(_patch(150, 190, lambda d, ss: (d.ellipse([50 * ss, 40 * ss, 100 * ss, 90 * ss], fill=(230, 240, 250, 255)),
                                                            d.pieslice([25 * ss, 100 * ss, 125 * ss, 200 * ss], 180, 360, fill=(230, 240, 250, 255)))), (pp, pp))
        win.alpha_composite(pip, (p + 600 - 150 - 22 - pp, p + 420 - 190 - 22 - pp))
        _c["telewin"] = win
    F.put(mk(win, cx, cy - 40), a=a, dy=idle(t, 5, 3))
    x0, y0 = cx - 300, cy - 250
    disc(F, x0 + 40, y0 + 40, 9, EMER, a * (0.6 + 0.4 * math.sin(t * 6)))
    F.put(mk(text("En línea", 24, WHITE, "Medium"), x0 + 104, y0 + 40 + idle(t, 5, 3)), a=a)
    secs = int(t * 1) + 241
    F.put(mk(text(f"{secs // 60:02d}:{secs % 60:02d}", 24, (200, 215, 232), "Medium", "mono"), x0 + 600 - 60, y0 + 40 + idle(t, 5, 3)), a=a)
    for i in range(5):
        hgt = 14 + 30 * abs(math.sin(t * 7 + i * 1.1)) * (0.5 + 0.5 * math.sin(t * 3 + i))
        def bar(d, ss, hgt=hgt): d.rounded_rectangle([0, 0, 12 * ss, hgt * ss], radius=6 * ss, fill=PRIMARY_LIGHT + (255,))
        F.put(mk(_patch(12, hgt, bar), cx - 260 + i * 20, cy + 110 + idle(t, 5, 3)), a=a)
    for i, col in enumerate([(255, 255, 255, 50), (255, 255, 255, 50), RED + (255,)]):
        disc(F, cx - 110 + i * 110, cy + 245, 40, col[:3], a * (col[3] / 255 if i < 2 else 1))
    def mic(d, ss): d.rounded_rectangle([14 * ss, 6 * ss, 26 * ss, 28 * ss], radius=6 * ss, fill=(255, 255, 255, 255)); d.arc([8 * ss, 12 * ss, 32 * ss, 34 * ss], 0, 180, fill=(255, 255, 255, 255), width=3 * ss)
    def camg(d, ss): d.rounded_rectangle([4 * ss, 10 * ss, 26 * ss, 30 * ss], radius=5 * ss, fill=(255, 255, 255, 255)); d.polygon([(26 * ss, 20 * ss), (36 * ss, 12 * ss), (36 * ss, 28 * ss)], fill=(255, 255, 255, 255))
    def endg(d, ss): d.rounded_rectangle([4 * ss, 14 * ss, 36 * ss, 26 * ss], radius=6 * ss, fill=(255, 255, 255, 255))
    for i, g in enumerate([mic, camg, endg]):
        F.put(mk(_patch(40, 40, g), cx - 110 + i * 110, cy + 245), a=a)


ROUTE = [(-300, 230), (-300, 120), (-120, 120), (-120, -40), (120, -40), (120, -170), (290, -170)]
def _route_pt(u):
    segs = [(ROUTE[i], ROUTE[i + 1]) for i in range(len(ROUTE) - 1)]
    lens = [math.dist(a, b) for a, b in segs]; tot = sum(lens)
    d = u * tot
    for (a, b), l in zip(segs, lens):
        if d <= l: return (lerp(a[0], b[0], d / l), lerp(a[1], b[1], d / l))
        d -= l
    return ROUTE[-1]


def draw_home(F, cx, cy, t, a, u, reached):
    if a <= 0: return
    mp = _c.get("map")
    if mp is None:
        def fn(d, ss):
            for x in range(-360, 380, 120):
                d.line([((x + 380) * ss, 0), ((x + 380) * ss, 560 * ss)], fill=(255, 255, 255, 22), width=14 * ss)
            for y in range(-280, 300, 110):
                d.line([(0, (y + 280) * ss), (760 * ss, (y + 280) * ss)], fill=(255, 255, 255, 22), width=14 * ss)
        mp = _patch(760, 560, fn); _c["map"] = mp
    F.put(mk(mp, cx, cy), a=a * 0.9)
    # route drawn progressively (dotted)
    n = 60
    for i in range(int(n * u)):
        x, y = _route_pt(i / n)
        disc(F, cx + x, cy + y, 6, ACCENT, a)
    # start pin (clinic)
    pin = _c.get("pin")
    if pin is None:
        pin = _patch(70, 90, lambda d, ss: (d.ellipse([0, 0, 70 * ss, 70 * ss], fill=PRIMARY_LIGHT + (255,)),
                                            d.polygon([(10 * ss, 52 * ss), (60 * ss, 52 * ss), (35 * ss, 90 * ss)], fill=PRIMARY_LIGHT + (255,)),
                                            d.ellipse([20 * ss, 20 * ss, 50 * ss, 50 * ss], fill=(255, 255, 255, 255))))
        _c["pin"] = pin
    F.put(mk(pin, cx + ROUTE[0][0], cy + ROUTE[0][1] - 45), a=a)
    # house
    hs = _c.get("house")
    if hs is None:
        hs = _patch(180, 170, lambda d, ss: (d.polygon([(90 * ss, 0), (180 * ss, 74 * ss), (0, 74 * ss)], fill=PRIMARY_LIGHT + (255,)),
                                             d.rounded_rectangle([22 * ss, 66 * ss, 158 * ss, 170 * ss], radius=10 * ss, fill=(238, 246, 252, 255)),
                                             d.rounded_rectangle([72 * ss, 104 * ss, 108 * ss, 170 * ss], radius=6 * ss, fill=PRIMARY + (255,)),
                                             d.rounded_rectangle([118 * ss, 90 * ss, 146 * ss, 118 * ss], radius=4 * ss, fill=ACCENT + (255,))))
        _c["house"] = hs
    hx, hy = cx + ROUTE[-1][0] + 30, cy + ROUTE[-1][1] - 70
    if reached > 0:
        glow_box(F, (hx - 100, hy - 95, hx + 100, hy + 95), ACCENT, reached * (0.6 + 0.4 * math.sin(t * 5)), rad=40, width=4)
    F.put(mk(hs, hx, hy), a=a, s=pulse(t, 0, 0) * (1 + 0.08 * reached * math.sin(math.pi * clamp(reached))))
    # moving medical bag
    bx, by = _route_pt(u)
    bag = _c.get("bag")
    if bag is None:
        bag = _patch(84, 70, lambda d, ss: (d.rounded_rectangle([0, 12 * ss, 84 * ss, 70 * ss], radius=12 * ss, fill=(255, 255, 255, 255)),
                                            d.rounded_rectangle([26 * ss, 0, 58 * ss, 18 * ss], radius=6 * ss, outline=(255, 255, 255, 255), width=5 * ss),
                                            d.rectangle([37 * ss, 24 * ss, 47 * ss, 58 * ss], fill=RED + (255,)),
                                            d.rectangle([25 * ss, 36 * ss, 59 * ss, 46 * ss], fill=RED + (255,))))
        _c["bag"] = bag
    if 0 < u < 1:
        F.put(mk(bag, cx + bx, cy + by - 10), a=a, dy=-6 * abs(math.sin(t * 10)))


def sc_modes(t):
    F = Frame(ink_bg(t + 15, glows=((540, 800), (900, 1700))))
    particles(F, t + 15, n=20)
    w6 = lambda i: LW("modes", "p6", i)
    tc = [LW("modes", "p7", 0) - 0.12, LW("modes", "p8", 0) - 0.12, LW("modes", "p9", 0) - 0.12]
    dur = NX["modes"] - ST["modes"]
    # headline
    hp = e_inout(prog(t, tc[0] - 0.35, 0.5))
    words = [("Atiende", 0, WHITE, 0), ("como", 1, WHITE, 0), ("tú", 2, ACCENT, 1), ("quieras.", 3, ACCENT, 1)]
    for txt, i, col, line in words:
        p = prog(t, w6(i) - 0.08, 0.4)
        if p <= 0: continue
        im = text(txt, 120, col, "SemiBold", "display")
        line_w = [text("Atiende", 120, WHITE, "SemiBold", "display").width + text("como", 120, WHITE, "SemiBold", "display").width + 30,
                  text("tú", 120, ACCENT, "SemiBold", "display").width + text("quieras.", 120, ACCENT, "SemiBold", "display").width + 30][line]
        xoff = 0 if i % 2 == 0 else (text(words[i - 1][0], 120, words[i - 1][2], "SemiBold", "display").width + 30)
        x = 540 - line_w / 2 + xoff + im.width / 2
        y = [800, 940][line]
        # collapse to top
        X = lerp(x, 540 + (x - 540) * 0.5, hp); Y = lerp(y, 220 + (y - 800) * 0.5, hp)
        F.put(mk(im, X, Y), dy=50 * (1 - e_out(p)), a=clamp(p * 2.5), s=lerp(1, 0.5, hp))
    # cards deck
    tri = e_inout(prog(t, dur - 0.65, 0.55))
    for k in range(3):
        p = prog(t, tc[k], 0.55)
        if p <= 0: continue
        depth = sum(e_inout(prog(t, tc[j], 0.5)) for j in range(k + 1, 3))
        x = 540 + 1100 * (1 - e_out(p)) - 70 * depth
        sc = (0.96 ** depth) * lerp(0.9, 1, e_out(p))
        rot = 8 * (1 - e_out(p)) - 2.5 * depth
        dim = 1 - 0.25 * min(depth, 2)
        y = MCY + 40 * depth
        # triptych arrangement at the end
        X = lerp(x, [205, 540, 875][k], tri); Y = lerp(y, 1000, tri); S = lerp(sc, 0.34, tri); R = lerp(rot, 0, tri)
        cimg = mode_card(k)
        F.put(mk(cimg, X, Y), s=S, rot=R, a=clamp(p * 3) * lerp(dim, 1, tri))
        if depth < 0.3 and tri < 0.05:
            ix, iy = X, Y - 170
            lt = t - tc[k]
            if k == 0: draw_clinic(F, ix, iy, lt, clamp(p * 2))
            elif k == 1: draw_tele(F, ix, iy, lt, clamp(p * 2))
            else:
                u = e_inout(prog(t, tc[2] + 0.35, LW("modes", "p9", 6) - tc[2] - 0.35))
                draw_home(F, ix, iy + 75, lt, clamp(p * 2), u, prog(t, LW("modes", "p9", 6), 0.3))
    if tri > 0:
        lab = text("Tú eliges la modalidad", 52, WHITE, "SemiBold", "display")
        F.put(mk(lab, 540, 700), a=tri, dy=30 * (1 - tri))
    return np.asarray(F.im.convert("RGB"))


# ================================================================ 6. LAPTOP: real product footage
def analytics_content(t):
    """Analytics dashboard mock painted over a real portal frame (sidebar stays real)."""
    if "anabase" not in _c:
        fr = clip_frame("conf", 100).copy()
        fr[:, 380:] = (8, 16, 30)
        im = Image.fromarray(fr).convert("RGBA")
        d = ImageDraw.Draw(im)
        d.text((420, 130), "Analíticas", font=font(56, "Bold"), fill=WHITE + (255,), anchor="ls")
        d.text((420, 178), "Clínica Central · Últimos 30 días", font=font(28, "Regular"), fill=SL400 + (255,), anchor="ls")
        for i, lab in enumerate(["30 días", "Trimestre", "Año"]):
            x = 1290 + i * 140
            d.rounded_rectangle([x, 96, x + 130, 146], radius=10, fill=(PRIMARY_LIGHT if i == 0 else (24, 34, 50)) + (255,))
            d.text((x + 65, 121), lab, font=font(22, "Medium"), fill=((8, 16, 28) if i == 0 else (200, 210, 222)) + (255,), anchor="mm")
        _c["anabase"] = im
    im = _c["anabase"].copy()
    d = ImageDraw.Draw(im)
    p = e_out(clamp(t / 1.2))
    kpis = [("Citas", f"{int(128 * p)}", ACCENT), ("Ingresos estimados", f"L {int(52400 * p):,}", EMER), ("Atendidas", f"{int(112 * p)}", PRIMARY_LIGHT), ("Inasistencias", f"{int(5 * p)}", AMBER)]
    for i, (lab, val, col) in enumerate(kpis):
        x = 420 + i * 322
        d.rounded_rectangle([x, 210, x + 300, 360], radius=16, fill=(14, 22, 36, 255), outline=(40, 52, 70, 255), width=2)
        d.text((x + 24, 250), lab, font=font(24, "Medium"), fill=SL400 + (255,), anchor="lm")
        d.text((x + 24, 312), val, font=font(46, "Bold"), fill=WHITE + (255,), anchor="lm")
        d.ellipse([x + 262, 240, x + 278, 256], fill=col + (255,))
    d.rounded_rectangle([420, 390, 1180, 1000], radius=16, fill=(14, 22, 36, 255), outline=(40, 52, 70, 255), width=2)
    d.text((450, 430), "Citas por semana", font=font(28, "SemiBold"), fill=WHITE + (255,), anchor="lm")
    vals = [18, 24, 21, 29, 33, 31, 38, 44]
    for i, v in enumerate(vals):
        bp = e_out(clamp((t - 0.1 * i) / 0.9))
        h = v / 44 * 440 * bp
        x = 470 + i * 86
        d.rounded_rectangle([x, 960 - h, x + 56, 960], radius=8, fill=(PRIMARY_LIGHT if i == len(vals) - 1 else PRIMARY) + (255,))
    d.rounded_rectangle([1210, 390, 1690, 1000], radius=16, fill=(14, 22, 36, 255), outline=(40, 52, 70, 255), width=2)
    d.text((1240, 430), "Modalidades", font=font(28, "SemiBold"), fill=WHITE + (255,), anchor="lm")
    parts = [("Presencial", 0.62, PRIMARY_LIGHT), ("Telemedicina", 0.26, ACCENT), ("A domicilio", 0.12, EMER)]
    a0 = -90
    for lab, fr_, col in parts:
        a1 = a0 + 360 * fr_ * p
        d.pieslice([1300, 480, 1600, 780], a0, a1, fill=col + (255,))
        a0 = a1
    d.ellipse([1370, 550, 1530, 710], fill=(14, 22, 36, 255))
    for i, (lab, fr_, col) in enumerate(parts):
        y = 830 + i * 52
        d.rounded_rectangle([1250, y - 10, 1270, y + 10], radius=5, fill=col + (255,))
        d.text((1290, y), lab, font=font(24, "Medium"), fill=(210, 220, 232, 255), anchor="lm")
        d.text((1650, y), f"{int(fr_ * 100 * p)}%", font=font(24, "SemiBold"), fill=WHITE + (255,), anchor="rm")
    return np.asarray(im.convert("RGB"))


def sc_lap(t):
    S0 = ST["lap"]; T = t + S0
    w10 = lambda i: GW("p10", i); w11 = lambda i: GW("p11", i)
    t_price = w10(5) - 0.1; t_mod = w10(8) - 0.15
    t_conf = w11(0) - 0.15; t_sign = w11(5) - 0.15; t_ana = w11(9) - 0.2
    if T < t_price:
        content = clip_frame("sched", (T - S0) * 30); chip = "Horario"
    elif T < t_mod:
        content = clip_frame("price", (T - t_price) * 30); chip = "Precios en Lempiras"
    elif T < t_conf:
        content = clip_frame("sched", 25); chip = "Por modalidad"
    elif T < t_sign:
        content = clip_frame("conf", 79 - (w11(4) + 0.05 - T) * 30); chip = "Confirma al instante"
    elif T < t_ana:
        content = clip_frame("sign", 20 + (T - t_sign) * 40); chip = "Expediente clínico"
    else:
        content = analytics_content(T - t_ana); chip = "Analíticas"
    keys = [(S0, (1055, 330), 0.95), (S0 + 0.6, (1055, 300), 1.55), (w10(2), (1055, 300), 1.55), (w10(2) + 0.6, (1000, 560), 1.5),
            (t_price, (1000, 560), 1.5), (t_price + 0.35, (1240, 470), 1.65), (t_mod, (1240, 470), 1.65), (t_mod + 0.35, (1055, 300), 1.6),
            (t_conf, (1055, 300), 1.6), (t_conf + 0.35, (865, 600), 1.55), (t_sign, (865, 600), 1.55), (t_sign + 0.35, (880, 560), 1.5),
            (t_ana, (880, 560), 1.5), (t_ana + 0.4, (1050, 560), 1.18), (99, (1050, 560), 1.18)]
    for k in range(len(keys) - 1):
        ta, pa, za = keys[k]; tb, pb, zb = keys[k + 1]
        if T <= tb:
            u = e_inout(clamp((T - ta) / max(1e-3, tb - ta)))
            cam = ((lerp(pa[0], pb[0], u), lerp(pa[1], pb[1], u)), lerp(za, zb, u)); break
    fl = max([1 - clamp(abs(T - ts) / 0.12) for ts in (t_price, t_mod, t_conf, t_sign, t_ana)])
    base = ink_bg(t + 20, glows=((540, 860), (900, 1700)))
    F0 = Frame(base); particles(F0, t + 20, n=20)
    arr, H = laptop(F0.im, content, t, cam, flash=fl)
    # overlays in screen space
    if t_price + 0.6 < T < t_mod:
        arr = poly_glow(arr, screen_poly(H, (1580, 360, 1710, 660)), ACCENT, clamp((T - w10(7) + 0.1) / 0.2))
    if t_mod < T < t_conf:
        k = int((T - t_mod - 0.3) / 0.3)
        rects = [(420, 305, 830, 400), (850, 305, 1260, 400), (1280, 305, 1690, 400)]
        for i, r in enumerate(rects):
            if k >= i: arr = poly_glow(arr, screen_poly(H, r), ACCENT, 0.9)
    F = Frame(arr)
    # chip label
    chips = [(S0, t_price, "Horario"), (t_price, t_mod, "Precios en Lempiras"), (t_mod, t_conf, "Por modalidad"),
             (t_conf, t_sign, "Confirma al instante"), (t_sign, t_ana, "Expediente clínico"), (t_ana, 99, "Analíticas")]
    for a0, a1, lab in chips:
        if a0 - 0.05 <= T < a1 + 0.2:
            pin = clamp((T - a0) / 0.25); pout = clamp((T - a1) / 0.2)
            F.put(mk(pill(lab, 50, PRIMARY, WHITE, pad=(42, 18), weight="Bold"), 540, 300), dy=40 * (1 - e_out(pin)) - 60 * e_out(pout),
                  a=pin * (1 - pout), s=0.9 + 0.1 * e_back(pin))
    # toasts
    tcl = w11(4) + 0.08
    tp = prog(T, tcl, 0.35)
    if tp > 0 and T < t_sign + 0.1:
        F.put(mk(pill("Cita confirmada", 34, EMER, WHITE, pad=(32, 16), weight="SemiBold", icon="check"), 540, 440), dy=-30 * (1 - e_out(tp)), a=clamp(tp * 3) * (1 - prog(T, t_sign - 0.1, 0.2)))
    ts2 = t_sign + (93 - 20) / 40
    tp = prog(T, ts2, 0.35)
    if tp > 0 and T < t_ana + 0.1:
        F.put(mk(pill("Nota firmada", 34, EMER, WHITE, pad=(32, 16), weight="SemiBold", icon="check"), 540, 440), dy=-30 * (1 - e_out(tp)), a=clamp(tp * 3) * (1 - prog(T, t_ana - 0.1, 0.2)))
    return np.asarray(F.im.convert("RGB"))


# ================================================================ 7. PRIMARY: Nova. Tu consulta, en orden.
def sc_brand(t):
    F = Frame(ink_bg(t + 33, glows=((540, 700), (150, 1600))))
    particles(F, t + 33, n=24)
    halo = _c.get("halo2")
    if halo is None:
        halo = Image.new("RGBA", (1000, 700), (0, 0, 0, 0))
        ImageDraw.Draw(halo).ellipse([200, 200, 800, 500], fill=PRIMARY_LIGHT + (70,))
        halo = halo.filter(ImageFilter.GaussianBlur(120)); _c["halo2"] = halo
    F.put(mk(halo, 540, 640), a=clamp(t / 0.5))
    draw_logo(F, 540, 640, 200, t, t0=-0.2, beat=(LW("brand", "p12", 0) + 0.1,))
    w = lambda i: LW("brand", "p12", i)
    l1 = text("Tu consulta,", 118, WHITE, "SemiBold", "display"); l2 = text("en orden.", 118, ACCENT, "SemiBold", "display")
    p = prog(t, w(1) - 0.08, 0.45); F.put(mk(l1, 540, 930), dy=50 * (1 - e_out(p)), a=clamp(p * 2.5))
    p = prog(t, w(3) - 0.08, 0.45); F.put(mk(l2, 540, 1070), dy=50 * (1 - e_out(p)), a=clamp(p * 2.5))
    up = e_out(prog(t, w(4) + 0.25, 0.4))
    if up > 0:
        ww = l2.width * 0.86 * up
        F.over(_patch(max(2, ww), 14, lambda d, ss: d.rounded_rectangle([0, 0, ww * ss, 14 * ss], radius=7 * ss, fill=ACCENT + (255,))), 540 - l2.width * 0.43, 1140)
    lab = text("PRESENCIAL · TELEMEDICINA · A DOMICILIO", 28, (190, 210, 230), "Medium", "mono", track=4)
    p = prog(t, 0.6, 0.5); F.put(mk(lab, 540, 1290), a=p * 0.9)
    return np.asarray(F.im.convert("RGB"))


# ================================================================ 8. CTA: be one of the first doctors
DOCS = [("CM", "Medicina interna"), ("SM", "Cardiología"), ("LR", "Pediatría"), ("AP", "Ginecología"),
        ("JZ", "Dermatología"), ("MF", "Psicología"), ("ER", "Ortopedia"), ("HP", "Odontología"),
        ("DG", "Nutrición"), ("KV", "Neurología"), ("RA", "Oftalmología"), ("NB", "Pediatría"),
        ("PL", "Medicina general"), ("TC", "Urología"), ("FO", "Endocrinología")]
YOU = 6  # grid index of the "Tú" slot
def doc_avatar(k):
    key = ("doc", k)
    if key not in _c:
        cols = [PRIMARY_DARK, PRIMARY, PRIMARY_DEEP, (20, 90, 140)]
        ini, spec = DOCS[k]
        im = Image.new("RGBA", (240, 230), (0, 0, 0, 0))
        av = _patch(150, 150, lambda d, ss: d.ellipse([0, 0, 150 * ss - 1, 150 * ss - 1], fill=cols[k % 4] + (255,), outline=(255, 255, 255, 60), width=3 * ss))
        im.alpha_composite(av, (45, 0))
        it = text(ini, 50, WHITE, "SemiBold")
        im.alpha_composite(it, (int(120 - it.width / 2), int(75 - it.height / 2)))
        st = text(spec, 22, (180, 198, 220), "Medium")
        im.alpha_composite(st, (int(120 - st.width / 2), 168))
        _c[key] = im
    return _c[key]


def you_slot(t):
    im = Image.new("RGBA", (240, 230), (0, 0, 0, 0))
    def fn(d, ss):
        n = 28
        for i in range(n):
            a0 = i * 360 / n + t * 30
            d.arc([4 * ss, 4 * ss, 146 * ss, 146 * ss], a0, a0 + 360 / n * 0.55, fill=ACCENT + (255,), width=5 * ss)
        d.line([75 * ss, 52 * ss, 75 * ss, 98 * ss], fill=ACCENT + (255,), width=7 * ss)
        d.line([52 * ss, 75 * ss, 98 * ss, 75 * ss], fill=ACCENT + (255,), width=7 * ss)
    im.alpha_composite(_patch(150, 150, fn), (45, 0))
    st = text("Tú", 30, ACCENT, "Bold")
    im.alpha_composite(st, (int(120 - st.width / 2), 166))
    return im


def sc_cta(t):
    F = Frame(ink_bg(t + 37, glows=((540, 900), (900, 1700))))
    particles(F, t + 37, n=24)
    w = lambda i: LW("cta", "p13", i)
    tz = w(8) - 0.25                      # "Crea": zoom into the "Tú" slot
    z = e_inout(prog(t, tz, 0.55))
    # phase 1: grid of doctors
    if z < 1:
        ttl = text("Los primeros médicos", 74, WHITE, "SemiBold", "display")
        p = prog(t, 0.05, 0.45)
        F.put(mk(ttl, 540, 330), a=clamp(p * 2.5) * (1 - z), dy=40 * (1 - e_out(p)))
        sub = text("de Nova ya se están uniendo", 36, (190, 210, 230), "Medium")
        F.put(mk(sub, 540, 420), a=clamp(p * 2.5) * (1 - z))
        cols, rows = 4, 4
        k = 0
        yx, yy = None, None
        for idx in range(cols * rows):
            r, c = divmod(idx, cols)
            x = 540 + (c - 1.5) * 238; y = 640 + r * 232
            tp = 0.2 + 0.09 * idx
            s, a = pop(t, tp, 0.4)
            if idx == YOU:
                yx, yy = x, y
                continue
            if k >= len(DOCS): break
            F.put(mk(doc_avatar(k), x, y), s=s, a=a * (1 - z))
            k += 1
        if yx is not None:
            s, a = pop(t, w(7) - 0.4, 0.5)
            gl = prog(t, w(7) - 0.2, 0.6)
            if gl > 0:
                for q in range(2):
                    ripple(F, yx, yy - 40, t, w(7) - 0.1 + 0.4 * q, color=ACCENT, rmax=140, dur=0.8)
            zs = 1 + 6 * e_in(z)
            F.put(mk(you_slot(t), yx, yy), s=s * zs * pulse(t, w(7), 0.4, 0.1), a=a * (1 - z), anchor=(yx, yy - 40))
    # phase 2: CTA
    if z > 0:
        q = lambda d0, d=0.45: prog(t, tz + d0, d)
        draw_logo(F, 540, 400, 130, t, t0=-2, a=clamp(z * 2))
        l1 = text("Crea tu cuenta", 104, WHITE, "SemiBold", "display"); l2 = text("de médico.", 104, ACCENT, "SemiBold", "display")
        p = q(0.15); F.put(mk(l1, 540, 640), dy=40 * (1 - e_out(p)), a=clamp(p * 2.5))
        p = q(0.3); F.put(mk(l2, 540, 770), dy=40 * (1 - e_out(p)), a=clamp(p * 2.5))
        url = text("nova.example", 128, WHITE, "Bold")
        s, a = pop(t, w(12) - 0.1, 0.5, 1.8)
        U = mk(url, 540, 990)
        F.put(U, s=s * pulse(t, w(15), 0.4, 0.05), a=a)
        sheen(F, U, prog(t, w(15) + 0.1, 0.7), strength=0.7)
        btn = pill("Registrarme como médico  →", 44, ACCENT, INK, pad=(52, 26), weight="SemiBold")
        s2, a2 = pop(t, w(13), 0.5)
        tap = w(15) + 0.55
        F.put(mk(btn, 540, 1200), s=s2 * (1 - 0.06 * math.sin(math.pi * prog(t, tap, 0.2))) * pulse(t, tap + 1.0, 0.45, 0.05), a=a2)
        ripple(F, 540, 1200, t, tap, color=WHITE, rmax=260, width=8, dur=0.8)
        lab = text("PRESENCIAL · TELEMEDICINA · A DOMICILIO", 26, (190, 210, 230), "Medium", "mono", track=4)
        F.put(mk(lab, 540, 1340), a=q(0.6) * 0.9)
    return np.asarray(F.im.convert("RGB"))


FN = {"hook": sc_hook, "fill": sc_fill, "logo": sc_logo, "link": sc_link, "modes": sc_modes, "lap": sc_lap,
      "brand": sc_brand, "cta": sc_cta}


# ================================================================ captions
CAPS = [("p1", [("DOCTOR...", 0), ("DOCTORA...", 1)]),
        ("p2", [("¿CUÁNTOS", 0), ("MENSAJES", 1)]), ("p2", [("CONTESTASTE", 2), ("HOY", 3)]),
        ("p2", [("SOLO", 4), ("PARA", 5), ("AGENDAR", 6), ("CITAS?", 7)]),
        ("p3", [("¿Y", 0), ("SI", 1), ("TU", 2), ("AGENDA", 3)]), ("p3", [("SE", 4), ("LLENARA", 5), ("SOLA?", 6)]),
        ("p5", [("COMPARTE", 0), ("TU", 1), ("ENLACE", 2)]), ("p5", [("EN", 3), ("INSTAGRAM", 4), ("O", 5), ("WHATSAPP", 6)]),
        ("p5", [("Y", 7), ("TUS", 8), ("PACIENTES", 9)]), ("p5", [("AGENDAN", 10), ("DIRECTO", 11), ("CONTIGO,", 12)]),
        ("p5", [("EN", 13), ("TU", 14), ("HORARIO", 15)]),
        ("p7", [("EN", 0), ("TU", 1), ("CLÍNICA,", 2)]), ("p8", [("POR", 0), ("TELEMEDICINA,", 1)]),
        ("p9", [("O", 0), ("VISITANDO", 1)]), ("p9", [("A", 2), ("TUS", 3), ("PACIENTES", 4)]), ("p9", [("EN", 5), ("CASA", 6)]),
        ("p10", [("DEFINE", 0), ("TUS", 1), ("HORARIOS", 2)]), ("p10", [("Y", 3), ("TUS", 4), ("PRECIOS", 5)]),
        ("p10", [("EN", 6), ("LEMPIRAS", 7)]), ("p10", [("PARA", 8), ("CADA", 9), ("MODALIDAD", 10)]),
        ("p11", [("CONFIRMA", 0), ("TUS", 1), ("CITAS", 2)]), ("p11", [("AL", 3), ("INSTANTE", 4)]),
        ("p11", [("LLEVA", 5), ("TUS", 6), ("EXPEDIENTES", 7)]), ("p11", [("CLÍNICOS", 8)]),
        ("p11", [("Y", 9), ("MIRA", 10), ("TUS", 11), ("ANALÍTICAS", 12)]), ("p11", [("EN", 13), ("UN", 14), ("SOLO", 15), ("PANEL", 16)]),
        ("p13", [("ÚNETE", 0), ("A", 1), ("LOS", 2), ("PRIMEROS", 3)]), ("p13", [("MÉDICOS", 4), ("DE", 5), ("LA", 6), ("PLATAFORMA", 7)])]
CAP = Captions(TL, CAPS, cuts=(ST["logo"], ST["modes"], ST["brand"], GW("p13", 8) - 0.3))
frame_at = compose(TL, FN, TRANS)


def render_t(t):
    a = frame_at(t)
    if CAPTIONS: a = CAP.draw(a, t)
    return fade_out(a, t, END)


if __name__ == "__main__":
    cli(render_t, END, TL)
