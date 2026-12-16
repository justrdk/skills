"""Rendering core for promo videos: brand kit, palette, easing, compositor, shapes, type, logo, 3D laptop.

Paths: the brand kit comes from MV_BRAND (or the path stored in <work>/.brand); bundled fonts from the skill's
assets/; per-video files (vo/, assets/clips/, out/) live in the work directory, MV_WORK.
"""
import os, math, json, glob, random, re
import numpy as np, cv2
from PIL import Image, ImageDraw, ImageFilter, ImageFont

SKILL = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
ASSETS = os.path.join(SKILL, "assets")
WORK = os.environ.get("MV_WORK") or os.getcwd()
HERE = WORK  # back-compat name used by older scene files
OW, OH, FPS = 1080, 1920, 30


def ffmpeg_bin():
    try:
        import imageio_ffmpeg
        return imageio_ffmpeg.get_ffmpeg_exe()
    except Exception:
        return "ffmpeg"


FFMPEG = ffmpeg_bin()

# ---------------------------------------------------------------- brand kit
def brand_dir():
    d = os.environ.get("MV_BRAND")
    ref = os.path.join(WORK, ".brand")
    if not d and os.path.exists(ref):
        d = open(ref).read().strip()
    if not d or not os.path.exists(os.path.join(d, "brand.json")):
        raise SystemExit("no brand kit: set MV_BRAND or create the work dir with new.sh <dir> <brand-dir> "
                         "(format: references/brand-kit.md)")
    return os.path.abspath(d)


BRAND_DIR = brand_dir()
BRAND = json.load(open(os.path.join(BRAND_DIR, "brand.json")))


def brand_path(p):
    return p if os.path.isabs(p) else os.path.normpath(os.path.join(BRAND_DIR, p))


def hex_rgb(h):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def mix(a, b, u):
    return tuple(int(round(x + (y - x) * u)) for x, y in zip(a, b))


WHITE = (255, 255, 255)
_c = BRAND.get("colors", {})
def _col(name, default):
    return hex_rgb(_c[name]) if name in _c else default


PRIMARY = _col("primary", (79, 70, 229))
PRIMARY_LIGHT = _col("primary_light", mix(PRIMARY, WHITE, 0.28))
PRIMARY_DARK = _col("primary_dark", mix(PRIMARY, (0, 0, 0), 0.22))
PRIMARY_DEEP = _col("primary_deep", mix(PRIMARY, (0, 0, 0), 0.55))
ACCENT = _col("accent", mix(PRIMARY, WHITE, 0.6))
# The stage is dark: blocks and captions draw white text on it. Keep "background" near black.
BG = _col("background", mix(PRIMARY, (0, 0, 0), 0.9))
BG_TOP = mix(BG, PRIMARY, 0.14)
SURFACE = mix(BG, PRIMARY, 0.24)
INK = BG
SL50 = (248, 250, 252); SL100 = (241, 245, 249); SL200 = (226, 232, 240); SL400 = (148, 163, 184)
SL500 = (100, 116, 139); SL800 = (30, 41, 59); SL900 = (15, 23, 42); SL950 = (2, 8, 23)
AMBER = (245, 158, 11); AMBER100 = (254, 243, 199); EMER = (16, 185, 129); RED = (239, 68, 68)


# ---------------------------------------------------------------- easing
def clamp(v, a=0.0, b=1.0): return max(a, min(b, v))
def prog(t, t0, d): return clamp((t - t0) / d) if d > 0 else float(t >= t0)
def e_out(p): return 1 - (1 - p) ** 3
def e_in(p): return p ** 3
def e_inout(p): return 4 * p ** 3 if p < .5 else 1 - (-2 * p + 2) ** 3 / 2
def e_back(p, s=1.70158):
    p -= 1
    return 1 + (s + 1) * p ** 3 + s * p ** 2
def pop(t, t0, d=0.45, s=2.2):
    p = prog(t, t0, d)
    return (e_back(p, s) if p > 0 else 0.0), clamp((t - t0) / 0.12)
def pulse(t, t0, d=0.4, amt=0.08):
    p = prog(t, t0, d)
    return 1 + amt * math.sin(math.pi * p) if 0 < p < 1 else 1.0
def idle(t, amp, period, phase=0.0): return amp * math.sin(2 * math.pi * t / period + phase)
def lerp(a, b, u): return a + (b - a) * u


# ---------------------------------------------------------------- compositor
class Frame:
    def __init__(self, base):
        self.im = base.convert("RGBA").copy() if isinstance(base, Image.Image) else Image.fromarray(base).convert("RGBA")

    def put(self, L, dx=0.0, dy=0.0, s=1.0, rot=0.0, a=1.0, anchor=None, crop=None):
        if a <= 0.003 or s <= 0.01:
            return
        img = L["img"]; px, py = L["pos"]
        if crop is not None:
            w, h = img.size
            box = (int(crop[0] * w), int(crop[1] * h), max(1, int(crop[2] * w)), max(1, int(crop[3] * h)))
            if box[2] <= box[0] or box[3] <= box[1]:
                return
            img = img.crop(box); px += box[0]; py += box[1]
        if a < 1:
            r, g, b, al = img.split()
            img = Image.merge("RGBA", (r, g, b, al.point(lambda v: int(v * a))))
        ax, ay = anchor if anchor else L["ctr"]
        if abs(s - 1) < 1e-4 and abs(rot) < 1e-3:
            self._paste(img, px + dx, py + dy); return
        w, h = img.size
        th = math.radians(rot); c, sn = math.cos(th), math.sin(th)
        pts = []
        for (u, v) in [(px, py), (px + w, py), (px, py + h), (px + w, py + h)]:
            qx, qy = (u - ax) * s, (v - ay) * s
            pts.append((ax + c * qx - sn * qy + dx, ay + sn * qx + c * qy + dy))
        xs = [p[0] for p in pts]; ys = [p[1] for p in pts]
        ox, oy = math.floor(min(xs)), math.floor(min(ys))
        ow, oh = math.ceil(max(xs)) - ox + 1, math.ceil(max(ys)) - oy + 1
        ic, isn = c / s, -sn / s
        a0, b0, d0, e0 = ic, -isn, isn, ic
        cx_ = a0 * (ox - ax - dx) + b0 * (oy - ay - dy) + ax - px
        cy_ = d0 * (ox - ax - dx) + e0 * (oy - ay - dy) + ay - py
        out = img.transform((ow, oh), Image.AFFINE, (a0, b0, cx_, d0, e0, cy_), resample=Image.BICUBIC)
        self._paste(out, ox, oy)

    def _paste(self, img, ox, oy):
        ox, oy = int(round(ox)), int(round(oy))
        w, h = img.size
        x0, y0, x1, y1 = max(0, ox), max(0, oy), min(OW, ox + w), min(OH, oy + h)
        if x1 <= x0 or y1 <= y0:
            return
        if (x0, y0, x1, y1) != (ox, oy, ox + w, oy + h):
            img = img.crop((x0 - ox, y0 - oy, x1 - ox, y1 - oy))
        self.im.alpha_composite(img, (x0, y0))

    def over(self, patch, x, y): self._paste(patch, x, y)


def mk(img, cx, cy):
    w, h = img.size
    return dict(img=img, pos=(cx - w / 2, cy - h / 2), ctr=(cx, cy), size=(w, h))


def patch(w, h, fn, ss=2):
    """Draw with fn(ImageDraw, ss) on a 2x supersampled RGBA canvas, return it downscaled (anti-aliased)."""
    w, h = max(1, int(math.ceil(w))), max(1, int(math.ceil(h)))
    im = Image.new("RGBA", (w * ss, h * ss), (0, 0, 0, 0))
    fn(ImageDraw.Draw(im), ss)
    return im.resize((w, h), Image.LANCZOS)


_patch = patch


def ring(F, cx, cy, r, width, color, a):
    if a <= 0 or r <= 0: return
    pad = width + 4; size = 2 * (r + pad)
    F.over(patch(size, size, lambda d, ss: d.ellipse([pad * ss, pad * ss, (size - pad) * ss, (size - pad) * ss], outline=color + (int(255 * a),), width=max(1, int(width * ss)))), cx - size / 2, cy - size / 2)


def disc(F, cx, cy, r, color, a):
    if a <= 0 or r <= 0: return
    size = 2 * r + 4
    F.over(patch(size, size, lambda d, ss: d.ellipse([2 * ss, 2 * ss, (size - 2) * ss, (size - 2) * ss], fill=color + (int(255 * clamp(a)),))), cx - size / 2, cy - size / 2)


def sparkle(F, cx, cy, r, color, a, rot=0):
    if a <= 0 or r <= 1: return
    size = 2 * r + 4
    def fn(d, ss):
        c = size * ss / 2; pts = []
        for k in range(8):
            ang = math.radians(rot + k * 45); rr = (r if k % 2 == 0 else r * 0.28) * ss
            pts.append((c + rr * math.cos(ang), c + rr * math.sin(ang)))
        d.polygon(pts, fill=color + (int(255 * clamp(a)),))
    F.over(patch(size, size, fn), cx - size / 2, cy - size / 2)


def glow_box(F, box, color, a, rad=18, width=5, grow=0.0, glow=10):
    if a <= 0: return
    x0, y0, x1, y1 = box
    x0 -= grow; y0 -= grow; x1 += grow; y1 += grow
    x0, y0, x1, y1 = int(round(x0)), int(round(y0)), int(round(x1)), int(round(y1))
    pad = 30; w, h = x1 - x0 + 2 * pad, y1 - y0 + 2 * pad
    base = Image.new("RGBA", (int(w), int(h)), (0, 0, 0, 0))
    ImageDraw.Draw(base).rounded_rectangle([pad, pad, w - pad, h - pad], radius=rad, outline=color + (255,), width=int(width + 6))
    out = Image.alpha_composite(base.filter(ImageFilter.GaussianBlur(glow)),
                                patch(w, h, lambda d, ss: d.rounded_rectangle([pad * ss, pad * ss, (w - pad) * ss, (h - pad) * ss], radius=rad * ss, outline=color + (255,), width=int(width * ss))))
    out.putalpha(out.split()[3].point(lambda v: int(v * clamp(a))))
    F.over(out, x0 - pad, y0 - pad)


def sheen(F, L, p, dx=0, dy=0, strength=0.55, width=0.18):
    if p <= 0 or p >= 1: return
    img = L["img"]; w, h = img.size
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    u = (xx / w) * 0.8 + (yy / h) * 0.2
    band = np.clip(1 - np.abs(u - (-0.2 + 1.4 * p)) / width, 0, 1) ** 2
    al = np.asarray(img.split()[3]).astype(np.float32) / 255
    over = Image.new("RGBA", (w, h), (255, 255, 255, 0)); over.putalpha(Image.fromarray((band * al * strength * 255).astype(np.uint8)))
    F.over(over, L["pos"][0] + dx, L["pos"][1] + dy)


def burst(F, cx, cy, t, t0, n=8, dist=110, color=PRIMARY_LIGHT, r=14, seed=0, dur=0.7, col2=ACCENT):
    p = prog(t, t0, dur)
    if p <= 0 or p >= 1: return
    rnd = random.Random(seed)
    for k in range(n):
        ang = 2 * math.pi * k / n + rnd.uniform(-.25, .25)
        dd = dist * rnd.uniform(.7, 1.15) * e_out(p)
        sparkle(F, cx + math.cos(ang) * dd, cy + math.sin(ang) * dd, r * rnd.uniform(.6, 1.1) * (1 - p ** 2),
                color if k % 2 == 0 else col2, 1 - p ** 3, rot=p * 90)


def ripple(F, cx, cy, t, t0, color=PRIMARY_LIGHT, rmax=110, dur=0.6, width=6):
    p = prog(t, t0, dur)
    if 0 < p < 1:
        ring(F, cx, cy, 12 + rmax * e_out(p), width * (1 - p) + 1, color, (1 - p) * 0.9)


# ---------------------------------------------------------------- typography
FONTS = {"ui": "Geist", "display": "Fraunces", "mono": "GeistMono"}
FONTS.update(BRAND.get("fonts", {}))


def font_path(fam):
    """fam: a role ("ui", "display", "mono"), a bundled family name, or a .ttf/.otf path in the brand kit."""
    f = FONTS.get(fam, fam)
    return brand_path(f) if f.lower().endswith((".ttf", ".otf")) else os.path.join(ASSETS, f"fonts/{f}.ttf")


_WEIGHTS = {"Light": 300, "Regular": 400, "Medium": 500, "SemiBold": 600, "Bold": 700, "Black": 900}
_fc = {}
def font(size, weight="Black", fam="ui"):
    k = (int(size), weight, fam)
    if k not in _fc:
        f = ImageFont.truetype(font_path(fam), int(size))
        try:
            f.set_variation_by_name(weight)
        except Exception:
            pass
        try:  # variable fonts with an optical-size axis (e.g. Fraunces) need explicit axes
            axes = f.get_variation_axes()
            if any(a["name"] in (b"Optical Size", "Optical Size") for a in axes):
                vals = []
                for ax in axes:
                    nm = ax["name"].decode() if isinstance(ax["name"], bytes) else ax["name"]
                    vals.append(ax["maximum"] if nm == "Optical Size" else _WEIGHTS.get(weight, 500) if nm == "Weight"
                                else 50 if nm == "Softness" else 0)
                f.set_variation_by_axes(vals)
        except Exception:
            pass
        _fc[k] = f
    return _fc[k]


_missing_seen = set()
def missing_glyphs(txt, fam="ui"):
    """Characters the font can't draw (they'd render as an empty 'tofu' box). The bundled fonts have no ✓ ✔ ★ etc:
    use check_mark()/pill(icon="check") or draw the symbol with patch()."""
    f = font(40, "Regular", fam)
    nd = bytes(f.getmask("\uffff"))
    return sorted({ch for ch in txt if ord(ch) > 0x7e and not ch.isspace() and bytes(f.getmask(ch)) == nd})


_tc = {}
def text(txt, size, color, weight="Black", fam="ui", alpha=255, track=0):
    k = (txt, size, color, weight, fam, alpha, track)
    if k in _tc: return _tc[k]
    if (txt, fam) not in _missing_seen:
        _missing_seen.add((txt, fam))
        miss = missing_glyphs(txt, fam)
        if miss:
            import sys
            print(f"WARNING: {fam} has no glyph for {miss} in {txt!r}: it will render as a box", file=sys.stderr)
    ss = 2
    f = font(size * ss, weight, fam)
    if track:
        widths = [f.getlength(ch) for ch in txt]
        tw = sum(widths) + track * ss * (len(txt) - 1)
        l, t, r, b = f.getbbox(txt)
        im = Image.new("RGBA", (int(tw + 16 * ss), int(b - t + 16 * ss)), (0, 0, 0, 0))
        d = ImageDraw.Draw(im); x = 8 * ss
        for ch, wv in zip(txt, widths):
            d.text((x, 8 * ss - t), ch, font=f, fill=color + (alpha,)); x += wv + track * ss
    else:
        l, t, r, b = f.getbbox(txt)
        im = Image.new("RGBA", (r - l + 16 * ss, b - t + 16 * ss), (0, 0, 0, 0))
        ImageDraw.Draw(im).text((8 * ss - l, 8 * ss - t), txt, font=f, fill=color + (alpha,))
    im = im.resize((max(1, im.width // ss), max(1, im.height // ss)), Image.LANCZOS)
    if len(_tc) > 600: _tc.clear()
    _tc[k] = im
    return im


def rrect(w, h, r, fill, outline=None, ow=0, shadow=0, shadow_a=150, grad=None):
    """rounded rect image with optional drop shadow and vertical gradient (grad=(c0,c1))."""
    pad = shadow * 2 + 4 if shadow else 4
    W, H = int(w + 2 * pad), int(h + 2 * pad)
    out = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    if shadow:
        sh = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        ImageDraw.Draw(sh).rounded_rectangle([pad, pad + shadow * 0.5, pad + w, pad + h + shadow * 0.5], radius=r, fill=(0, 0, 0, shadow_a))
        out.alpha_composite(sh.filter(ImageFilter.GaussianBlur(shadow)))
    m = patch(w, h, lambda d, ss: d.rounded_rectangle([0, 0, w * ss - 1, h * ss - 1], radius=r * ss, fill=(255, 255, 255, 255)))
    if grad:
        g = np.linspace(0, 1, int(h))[:, None, None]
        arr = (np.array(grad[0])[None, None] * (1 - g) + np.array(grad[1])[None, None] * g)
        arr = np.repeat(arr, int(w), 1).astype(np.uint8)
        body = Image.fromarray(arr).convert("RGBA")
    else:
        body = Image.new("RGBA", (int(w), int(h)), fill[:3] + (fill[3] if len(fill) > 3 else 255,))
    al = np.asarray(m.split()[3]).astype(np.float32) / 255 * (np.asarray(body.split()[3]).astype(np.float32) / 255)
    body.putalpha(Image.fromarray((al * 255).astype(np.uint8)))
    out.alpha_composite(body, (pad, pad))
    if outline:
        out.alpha_composite(patch(w, h, lambda d, ss: d.rounded_rectangle([0, 0, w * ss - 1, h * ss - 1], radius=r * ss, outline=outline, width=max(1, int(ow * ss)))), (pad, pad))
    return out


def check_mark(size, color, width=0.16):
    """Vector check mark (the fonts have no ✓ glyph)."""
    cs = int(size)
    return patch(cs, cs, lambda d, ss: d.line([(cs * .12 * ss, cs * .52 * ss), (cs * .4 * ss, cs * .8 * ss), (cs * .9 * ss, cs * .2 * ss)],
                                              fill=tuple(color[:3]) + (255,), width=max(1, int(cs * width * ss)), joint="curve"))


def pill(txt, size, bg, fg, pad=(40, 18), weight="Black", fam="ui", outline=None, icon=None):
    """Rounded label/button. icon="check" (vector tick, for success toasts) or any RGBA image, drawn before the text."""
    tl = text(txt, size, fg, weight, fam)
    ic = check_mark(size * 0.9, fg) if icon == "check" else icon
    gap = int(size * 0.45) if ic is not None else 0
    iw = ic.width if ic is not None else 0
    w, h = iw + gap + tl.width + 2 * pad[0], max(tl.height, ic.height if ic is not None else 0) + 2 * pad[1]
    im = rrect(w, h, h / 2, bg, outline=outline, ow=3 if outline else 0)
    o = (im.width - w) // 2
    if ic is not None:
        im.alpha_composite(ic, (o + pad[0], int((im.height - ic.height) / 2)))
    im.alpha_composite(tl, (o + pad[0] + iw + gap, int((im.height - tl.height) / 2)))
    return im


def rgb(F):
    return np.asarray(F.im.convert("RGB"))


def cam_at(T, keys):
    """Camera keyframes for laptop(): keys = [(time, (fx, fy), zoom), ...] in content coords, eased between keys.
    Hold = two keys with the same value. Returns ((fx, fy), zoom)."""
    if T <= keys[0][0]:
        return keys[0][1], keys[0][2]
    for (ta, pa, za), (tb, pb, zb) in zip(keys, keys[1:]):
        if T <= tb:
            u = e_inout(clamp((T - ta) / max(1e-3, tb - ta)))
            return (lerp(pa[0], pb[0], u), lerp(pa[1], pb[1], u)), lerp(za, zb, u)
    return keys[-1][1], keys[-1][2]


# ---------------------------------------------------------------- backgrounds
_bg = {}
def ink_bg(t, glows=((540, 700), (180, 1500)), grid=True):
    if "ink" not in _bg:
        g = np.linspace(0, 1, OH)[:, None, None]
        a = (np.array(BG_TOP)[None, None] * (1 - g) + np.array(BG)[None, None] * g)
        a = np.repeat(a, OW, 1).astype(np.float32)
        if grid:
            for k in range(-1, 40):
                x = int(20 + k * 72); y = int(14 + k * 72)
                if 0 <= x < OW: a[:, max(0, x - 1):x + 1] += 7
                if 0 <= y < OH: a[max(0, y - 1):y + 1, :] += 7
        _bg["ink"] = a
        yy, xx = np.mgrid[0:OH // 4, 0:OW // 4].astype(np.float32)
        _bg["yy"], _bg["xx"] = yy * 4, xx * 4
    a = _bg["ink"].copy()
    small = np.zeros((OH // 4, OW // 4, 3), np.float32)
    for k, (gx, gy) in enumerate(glows):
        cx = gx + idle(t, 70, 7 + k, k); cy = gy + idle(t, 50, 8 + k, k + 1)
        d = np.sqrt((_bg["xx"] - cx) ** 2 + (_bg["yy"] - cy) ** 2) / (850 if k == 0 else 650)
        m = np.clip(1 - d, 0, 1) ** 2 * (0.34 if k == 0 else 0.45)
        small += m[..., None] * np.array(PRIMARY if k == 0 else PRIMARY_DEEP, np.float32)
    a += cv2.resize(small, (OW, OH), interpolation=cv2.INTER_LINEAR)
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)).convert("RGBA")


def particles(F, t, n=28, seed=7, col=ACCENT, speed=(20, 60), alpha=(0.2, 0.55)):
    rnd = random.Random(seed)
    for k in range(n):
        x0 = rnd.uniform(0, OW); spd = rnd.uniform(*speed); y = (rnd.uniform(0, OH) - spd * t) % OH
        r = rnd.uniform(2, 4.5); a = alpha[0] + (alpha[1] - alpha[0]) * (0.5 + 0.5 * math.sin(t * rnd.uniform(1, 3) + k))
        if k % 4 == 0: sparkle(F, x0 + idle(t, 12, 5, k), y, r * 3, col, a)
        else: disc(F, x0 + idle(t, 12, 5, k), y, r, col, a * .7)


# ---------------------------------------------------------------- logo
_logo = {}
def logo_image(height):
    """The brand's logo file (SVG or PNG) at this height, or None if the kit has no logo."""
    if not BRAND.get("logo"):
        return None
    k = int(height)
    if k not in _logo:
        path = brand_path(BRAND["logo"])
        if path.lower().endswith(".svg"):
            import io, resvg_py
            png = bytes(resvg_py.svg_to_bytes(svg_string=open(path).read(), height=k))
            im = Image.open(io.BytesIO(png)).convert("RGBA")
        else:
            im = Image.open(path).convert("RGBA")
            im = im.resize((max(1, round(im.width * k / im.height)), k), Image.LANCZOS)
        _logo[k] = im
    return _logo[k]


def draw_logo(F, cx, cy, height, t, t0=0.0, beat=(), a=1.0, s=1.0, word=True):
    """Animated logo centred at (cx, cy): the mark pops in at t0, then the name cascades letter by letter.
    The name is drawn when there is no logo file, or when the kit says the file is a mark only
    ("logo_includes_name": false). `height` is the mark's height; the lockup is shrunk to fit 960 px."""
    mark = logo_image(height)
    name = BRAND["name"] if word and (mark is None or not BRAND.get("logo_includes_name", True)) else ""
    size = int(height * (0.78 if mark is not None else 1.0))
    letters = [text(ch, size, WHITE, "Bold", "display") if ch != " " else None for ch in name]
    f = font(size, "Bold", "display")
    adv = [f.getlength(ch) for ch in name]
    gap = height * 0.28 if mark is not None and name else 0
    total = (mark.width if mark is not None else 0) + gap + sum(adv)
    s *= min(1.0, 960 / max(1.0, total))
    for b in beat:
        s *= pulse(t, b, 0.22, 0.09) * pulse(t, b + 0.25, 0.22, 0.06)
    x = cx - total * s / 2
    if mark is not None:
        sc, al = pop(t, t0, 0.55)
        mx = x + mark.width * s / 2
        L = mk(mark, mx, cy)
        F.put(L, s=s * sc, a=al * a)
        if abs(s - 1) < 1e-3:
            sheen(F, L, prog(t, t0 + 0.55, 0.6))
        x += (mark.width + gap) * s
    nt, nb = f.getbbox(name)[1::2] if name else (0, 0)
    for k, (im, w) in enumerate(zip(letters, adv)):
        if im is not None:
            p = prog(t, t0 + 0.25 + 0.045 * k, 0.45)
            if p > 0:
                # text() crops to the glyph with 8 px padding; offset by its top so letters share a baseline
                y = cy + (f.getbbox(name[k])[1] - (nt + nb) / 2 - 8 + im.height / 2) * s
                F.put(mk(im, x + w * s / 2, y), dy=60 * (1 - e_back(p, 1.8)) * s, s=s, a=clamp(p * 3) * a)
        x += w * s


# ---------------------------------------------------------------- 3D laptop with product footage
CW, CH = 1728, 1080
_frames = {}
def clip_frame(name, idx):
    files = sorted(glob.glob(os.path.join(WORK, f"assets/clips/{name}/*.jpg")))
    idx = int(clamp(idx, 0, len(files) - 1))
    k = (name, idx)
    if k not in _frames:
        if len(_frames) > 30: _frames.clear()
        _frames[k] = cv2.cvtColor(cv2.imread(files[idx]), cv2.COLOR_BGR2RGB)
    return _frames[k]


def project(pts3, rx, ry, cx, cy, f=2600):
    out = []
    cxr, sxr = math.cos(rx), math.sin(rx); cyr, syr = math.cos(ry), math.sin(ry)
    for x, y, z in pts3:
        x1 = x * cyr + z * syr; z1 = -x * syr + z * cyr
        y2 = y * cxr - z1 * sxr; z2 = y * sxr + z1 * cxr
        s = f / (f + z2)
        out.append((cx + x1 * s, cy + y2 * s))
    return np.float32(out)


def laptop(base_im, content, t, cam, rot=(-7, -4), center=(540, 860), lw=980, glow=True, flash=0.0, overlay_fn=None):
    """Draw a 3D laptop showing `content` (CW x CH RGB array). cam=((cx,cy) content focus, zoom) or None for wide.
    Returns (frame RGB array, content->screen homography)."""
    lh = lw * CH / CW
    rx = math.radians(rot[0] + idle(t, 1.2, 5)); ry = math.radians(rot[1] + idle(t, 2.5, 6))
    cx, cy = center; b = 22
    lid = project([(-lw / 2 - b, -lh / 2 - b, 0), (lw / 2 + b, -lh / 2 - b, 0), (lw / 2 + b, lh / 2 + b + 14, 0), (-lw / 2 - b, lh / 2 + b + 14, 0)], rx, ry, cx, cy)
    scr = project([(-lw / 2, -lh / 2, 0), (lw / 2, -lh / 2, 0), (lw / 2, lh / 2, 0), (-lw / 2, lh / 2, 0)], rx, ry, cx, cy)
    deck = project([(-lw / 2 - 60, lh / 2 + b + 14, 0), (lw / 2 + 60, lh / 2 + b + 14, 0), (lw / 2 + 130, lh / 2 + b + 40, -330), (-lw / 2 - 130, lh / 2 + b + 40, -330)], rx, ry, cx, cy)
    lip = project([(-lw / 2 - 130, lh / 2 + b + 40, -330), (lw / 2 + 130, lh / 2 + b + 40, -330), (lw / 2 + 130, lh / 2 + b + 58, -330), (-lw / 2 - 130, lh / 2 + b + 58, -330)], rx, ry, cx, cy)
    Hs = cv2.getPerspectiveTransform(np.float32([[0, 0], [CW, 0], [CW, CH], [0, CH]]), scr)
    (fpx, fpy), z = cam
    v = Hs @ np.array([fpx, fpy, 1.0]); fx, fy = v[0] / v[2], v[1] / v[2]
    def C(pts):
        pts = np.asarray(pts, np.float32)
        return np.stack([(pts[:, 0] - fx) * z + OW / 2, (pts[:, 1] - fy) * z + OH / 2 - 40], 1).astype(np.float32)
    base = np.asarray(base_im.convert("RGB")).astype(np.float32)
    if glow:
        lc = C(lid); gx, gy = lc[:, 0].mean(), lc[:, 1].mean()
        yy, xx = np.mgrid[0:OH // 4, 0:OW // 4].astype(np.float32) * 4
        d = np.sqrt((xx - gx) ** 2 + (yy - gy - 60 * z) ** 2) / (720 * z)
        m = np.clip(1 - d, 0, 1) ** 2 * 0.3
        base += cv2.resize(m[..., None] * np.array(PRIMARY_LIGHT, np.float32), (OW, OH))
    base = np.clip(base, 0, 255).astype(np.uint8)
    def poly(pts, col): cv2.fillConvexPoly(base, np.round(C(pts) * 16).astype(np.int32), col, lineType=cv2.LINE_AA, shift=4)
    poly(deck, (52, 61, 76)); poly(lip, (30, 38, 50)); poly(lid, (22, 27, 36))
    cv2.polylines(base, [np.round(C(lid) * 16).astype(np.int32)], True, (70, 84, 104), 2, cv2.LINE_AA, shift=4)
    sc = C(scr)
    H = cv2.getPerspectiveTransform(np.float32([[0, 0], [CW, 0], [CW, CH], [0, CH]]), sc)
    warped = cv2.warpPerspective(content, H, (OW, OH), flags=cv2.INTER_LINEAR).astype(np.float32)
    if flash > 0: warped = warped * (1 - 0.35 * flash) + 255 * 0.35 * flash
    mask = np.zeros((OH, OW), np.uint8)
    cv2.fillConvexPoly(mask, np.round(sc * 16).astype(np.int32), 255, lineType=cv2.LINE_AA, shift=4)
    mf = (mask.astype(np.float32) / 255)[..., None]
    out = (base * (1 - mf) + warped * mf).astype(np.uint8)
    return out, H


def screen_poly(H, rect):
    x0, y0, x1, y1 = rect
    pts = np.float32([[x0, y0], [x1, y0], [x1, y1], [x0, y1]]).reshape(-1, 1, 2)
    return cv2.perspectiveTransform(pts, H).reshape(-1, 2)


def poly_glow(arr, pts, color, a, width=5):
    if a <= 0: return arr
    over = np.zeros_like(arr)
    p = np.round(pts * 16).astype(np.int32)
    cv2.polylines(over, [p], True, color, width * 3, cv2.LINE_AA, shift=4)
    blur = cv2.GaussianBlur(over, (0, 0), 9)
    cv2.polylines(over, [p], True, color, width, cv2.LINE_AA, shift=4)
    tot = np.clip(over.astype(np.float32) + blur.astype(np.float32) * 1.4, 0, 255)
    return np.clip(arr.astype(np.float32) + tot * a, 0, 255).astype(np.uint8)


# ---------------------------------------------------------------- transitions
def zoom_arr(a, z, cx=OW / 2, cy=OH / 2):
    M = np.float32([[z, 0, (1 - z) * cx], [0, z, (1 - z) * cy]])
    return cv2.warpAffine(a, M, (OW, OH), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)


def mblur(a, k, axis):
    k = int(k)
    if k < 3: return a
    return cv2.blur(a, (k, 1) if axis == 0 else (1, k))
