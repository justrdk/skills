"""Reusable scene pieces. `from mvlib.blocks import *`.

Everything returns cached RGBA images or draws into a Frame, so it is safe under the parallel renderer
(no function depends on an earlier frame having run).
"""
import math
import numpy as np
from PIL import Image
from .core import (PRIMARY, PRIMARY_LIGHT, PRIMARY_DARK, PRIMARY_DEEP, ACCENT, BG, SURFACE, WHITE, EMER, RED, Frame, mk, patch, text, rrect, pill,
                   disc, ring, prog, pop, e_out, e_back, clamp, lerp)

_c = {}


# ---------------------------------------------------------------- phone
def phone_body(w=640, h=1180, screen=None):
    """A modern phone: dark bezel, dynamic island, rounded screen. screen: RGBA/RGB image (w-40)x(h-40) (e.g. a
    `clips.py --phone` frame) or None for the brand gradient lock screen. Returns (image, pad); the screen's top-left is (pad+20, pad+20)."""
    k = ("phone", w, h) if screen is None else None  # never cache by screen: footage changes every frame
    if k in _c:
        return _c[k]
    body = rrect(w, h, 96, (16, 20, 28), outline=(70, 82, 100, 255), ow=3, shadow=40, shadow_a=200)
    sw, sh = w - 40, h - 40
    if screen is None:
        g = np.linspace(0, 1, sh)[:, None, None]
        arr = np.array(PRIMARY_DEEP)[None, None] * (1 - g) + np.array(BG)[None, None] * g
        arr = np.repeat(arr, sw, 1).astype(np.float32)
        yy, xx = np.mgrid[0:sh, 0:sw].astype(np.float32)
        d = np.sqrt((xx - sw * 0.3) ** 2 + (yy - sh * 0.25) ** 2) / 700
        arr += (np.clip(1 - d, 0, 1) ** 2 * 0.5)[..., None] * np.array(PRIMARY, np.float32)
        scr = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8)).convert("RGBA")
    else:
        scr = screen.convert("RGBA").resize((sw, sh))
    m = patch(sw, sh, lambda dd, ss: dd.rounded_rectangle([0, 0, sw * ss - 1, sh * ss - 1], radius=76 * ss, fill=(255, 255, 255, 255)))
    scr.putalpha(Image.fromarray((np.asarray(scr.split()[3]).astype(np.float32) * np.asarray(m.split()[3]) / 255).astype(np.uint8)))
    pad = (body.width - w) // 2
    body.alpha_composite(scr, (pad + 20, pad + 20))
    isl = rrect(170, 44, 22, (0, 0, 0, 255))
    body.alpha_composite(isl, (int(body.width / 2 - isl.width / 2), pad + 36))
    if k is not None:
        _c[k] = (body, pad)
    return body, pad


def notif_card(title, body, when="now", w=572, h=132):
    """Generic glass message notification (not any real app's UI)."""
    k = ("notif", title, body, when, w, h)
    if k in _c:
        return _c[k]
    card = rrect(w, h, 34, (255, 255, 255, 44), outline=(255, 255, 255, 40), ow=2)
    pad = (card.width - w) // 2
    ic = rrect(72, 72, 18, None, grad=(PRIMARY_LIGHT, PRIMARY_DARK))
    g = patch(72, 72, lambda d, ss: (d.rounded_rectangle([18 * ss, 20 * ss, 54 * ss, 46 * ss], radius=10 * ss, fill=(255, 255, 255, 255)),
                                     d.polygon([(26 * ss, 44 * ss), (24 * ss, 56 * ss), (36 * ss, 45 * ss)], fill=(255, 255, 255, 255))))
    ic.alpha_composite(g, ((ic.width - 72) // 2, (ic.height - 72) // 2))
    card.alpha_composite(ic, (pad + 22 - (ic.width - 72) // 2, pad + (h - 72) // 2 - (ic.height - 72) // 2))
    card.alpha_composite(text(title, 29, WHITE, "SemiBold"), (pad + 112, pad + 22))
    card.alpha_composite(text(body, 27, (226, 234, 244), "Regular"), (pad + 112, pad + 66))
    tt = text(when, 22, (170, 185, 205), "Regular")
    card.alpha_composite(tt, (pad + w - 30 - tt.width, pad + 24))
    _c[k] = card
    return card


def toast(txt, size=34, bg=EMER, fg=WHITE):
    """Success toast with a vector check ("✓" is not in the fonts)."""
    return pill(txt, size, bg, fg, pad=(32, 16), weight="SemiBold", icon="check")


def badge(n, size=38):
    """Red unread counter."""
    return pill(str(n), size, RED, WHITE, pad=(22, 10), weight="Bold")


# ---------------------------------------------------------------- map / location
def pin_glyph(size, col=PRIMARY_LIGHT, dot=WHITE):
    k = ("pin", size, col, dot)
    if k not in _c:
        s = size
        _c[k] = patch(s, s * 1.3, lambda d, ss: (d.ellipse([0, 0, s * ss, s * ss], fill=col + (255,)),
                                                 d.polygon([(s * .12 * ss, s * .72 * ss), (s * .88 * ss, s * .72 * ss), (s * .5 * ss, s * 1.3 * ss)], fill=col + (255,)),
                                                 d.ellipse([s * .3 * ss, s * .3 * ss, s * .7 * ss, s * .7 * ss], fill=dot + (255,))))
    return _c[k]


def ground_ripple(F, x, y, r, col, a, fill=False):
    """Flattened ellipse on the 'ground' under a pin (perspective ripple)."""
    if a <= 0:
        return
    w, h = 2 * r + 8, 0.7 * r + 8
    im = patch(w, h, lambda d, ss: d.ellipse([4 * ss, 4 * ss, (w - 4) * ss, (h - 4) * ss], fill=col + (int(110 * a),)) if fill
               else d.ellipse([4 * ss, 4 * ss, (w - 4) * ss, (h - 4) * ss], outline=col + (int(255 * a),), width=3 * ss))
    F.over(im, x - w / 2, y - h / 2)


def loc_pin(F, x, y, label, t, t0, col=PRIMARY_LIGHT):
    """Map pin that drops in at t0 with a ground ripple and a glass label underneath. (x, y) = pin tip."""
    p = prog(t, t0, 0.45)
    if p <= 0:
        return
    sc, al = pop(t, t0, 0.45, 2.4)
    rp = prog(t, t0 + 0.15, 0.9)
    if 0 < rp < 1:
        ground_ripple(F, x, y + 2, 16 + 70 * e_out(rp), col, (1 - rp) * 0.9)
    ground_ripple(F, x, y + 2, 14, col, 0.6 * al, fill=True)
    F.put(mk(pin_glyph(54, col), x, y - 40), dy=-60 * (1 - e_out(p)), s=sc, a=al, anchor=(x, y))
    if label:
        k = ("lab", label)
        if k not in _c:
            _c[k] = pill(label, 30, SURFACE + (235,), WHITE, pad=(24, 12), weight="SemiBold", outline=(255, 255, 255, 50))
        lp_ = prog(t, t0 + 0.12, 0.35)
        F.put(mk(_c[k], x, y + 58), a=clamp(lp_ * 3), dy=16 * (1 - e_out(lp_)))


def dashed_arc(F, p0, p1, bend, u, t, col=ACCENT, r=5, n=42):
    """Quadratic arc p0->p1 (control point = midpoint + bend) drawn up to fraction u as marching dots.
    Returns the head point (put a pin or a moving card there)."""
    cx_, cy_ = (p0[0] + p1[0]) / 2 + bend[0], (p0[1] + p1[1]) / 2 + bend[1]

    def q(s):
        return ((1 - s) ** 2 * p0[0] + 2 * (1 - s) * s * cx_ + s * s * p1[0],
                (1 - s) ** 2 * p0[1] + 2 * (1 - s) * s * cy_ + s * s * p1[1])
    for i in range(int(n * u)):
        s = (i + (t * 3) % 1) / n
        if s > u:
            break
        x, y = q(s)
        disc(F, x, y, r, col, 0.9)
    return q(u)


# ---------------------------------------------------------------- people
def avatar(initials, size=120, bg=PRIMARY, fg=WHITE):
    """Round initials avatar (use invented initials, never a real person)."""
    k = ("av", initials, size, bg, fg)
    if k not in _c:
        im = patch(size, size, lambda d, ss: d.ellipse([0, 0, size * ss - 1, size * ss - 1], fill=bg + (255,)))
        tl = text(initials, int(size * 0.36), fg, "Bold")
        im.alpha_composite(tl, ((size - tl.width) // 2, (size - tl.height) // 2))
        _c[k] = im
    return _c[k]


# ---------------------------------------------------------------- real-footage edits
def recolor(arr, box, c_from, c_to, c_other):
    """Re-tint a region of a footage frame (in place) so colour c_from becomes c_to, keeping anti-aliased text:
    pixels are projected on the c_from -> c_other axis. E.g. make an unselected tab look selected."""
    x0, y0, x1, y1 = box
    c_from, c_to, c_other = (np.array(c, np.float32) for c in (c_from, c_to, c_other))
    r = arr[y0:y1, x0:x1].astype(np.float32)
    ax = c_other - c_from
    v = np.clip(((r - c_from) @ ax) / (ax @ ax), 0, 1)[..., None]
    arr[y0:y1, x0:x1] = np.clip(c_to + v * (c_other - c_to), 0, 255).astype(np.uint8)
    return arr


def overwrite_text(arr, box, txt, size=20, color=(226, 232, 240), bg=None, weight="SemiBold"):
    """Paint over a text region of a footage frame (content coords) and write new text at the left of it.
    bg defaults to the region's median colour."""
    x0, y0, x1, y1 = box
    reg = arr[y0:y1, x0:x1]
    fill = tuple(int(v) for v in (bg if bg is not None else np.median(reg.reshape(-1, 3), 0)))
    arr[y0:y1, x0:x1] = fill
    tl = text(txt, size, color, weight)
    im = Image.fromarray(arr).convert("RGBA")  # not Frame: footage is CW x CH, Frame clips to OW x OH
    im.alpha_composite(tl, (int(x0), int((y0 + y1) / 2 - tl.height / 2)))
    arr[:] = np.asarray(im.convert("RGB"))
    return arr
