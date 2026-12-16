"""Scene composition, transitions, karaoke captions, parallel render and final mux.

A video is: scene functions fn(t_local) -> RGB uint8 array (OH, OW, 3), a Timeline, a TRANS table, and
captions. `cli(render_t, END)` gives every scenes.py the same command line:

    mvpy scenes.py stills 1.0 4.5 9.2     -> out/still_XX.XX.png  (look at these before a full render)
    mvpy scenes.py full cap               -> out/cap_noaudio.mp4  (parallel chunks, concatenated)
"""
import os, sys, math, subprocess, functools, re
import numpy as np
from PIL import Image
from .core import (OW, OH, FPS, WORK, FFMPEG, BRAND, BG, ACCENT, WHITE, Frame, mk, patch, text, clamp, e_inout, e_back,
                   zoom_arr, mblur)


# ---------------------------------------------------------------- transitions
def transition(kind, o, n, p):
    """Blend outgoing frame o into incoming n at progress p in [0,1]."""
    e = e_inout(p)
    if kind == "cut":
        return n if p >= 0.5 else o
    if kind == "fade":
        return (o * (1 - e) + n * e).astype(np.uint8)
    if kind == "flash":
        f = math.sin(math.pi * p)
        m = (o * (1 - e) + n * e).astype(np.float32)
        return np.clip(m + np.array(ACCENT, np.float32) * 0.55 * f, 0, 255).astype(np.uint8)
    if kind == "zoom":
        return (zoom_arr(o, 1 + 0.5 * e) * (1 - e) + zoom_arr(n, 1.12 - 0.12 * e) * e).astype(np.uint8)
    if kind == "zoomout":
        return (zoom_arr(o, 1 - 0.3 * e) * (1 - e) + zoom_arr(n, 1.15 - 0.15 * e) * e).astype(np.uint8)
    if kind == "push_left":
        sh = int(OW * e); fr = np.concatenate([o, n], 1)[:, sh:sh + OW]
        return mblur(fr, 90 * math.sin(math.pi * p), 0)
    if kind == "push_up":
        sh = int(OH * e); fr = np.concatenate([o, n], 0)[sh:sh + OH]
        return mblur(fr, 140 * math.sin(math.pi * p), 1)
    raise ValueError(f"unknown transition {kind}")


def compose(tl, FN, TRANS):
    """frame_at(t): runs the active scene (or the two overlapping scenes during a transition).
    TRANS maps an incoming scene name -> (kind, half_width_seconds); missing entries are hard cuts."""
    names = [n for n, _ in tl.SCN]

    def frame_at(t):
        for k in range(1, len(tl.SCN)):
            nm, tb = tl.SCN[k]
            kind, hw = TRANS.get(nm, ("cut", 0.0))
            if hw > 0 and tb - hw <= t < tb + hw:
                prev = names[k - 1]
                o = FN[prev](t - tl.ST[prev]); n = FN[nm](t - tb)
                return transition(kind, o, n, (t - (tb - hw)) / (2 * hw))
        cur = tl.scene_at(t)
        return FN[cur](t - tl.ST[cur])
    return frame_at


# ---------------------------------------------------------------- captions
_SMALL_WORDS = {
    "es": "a al de del el en la las lo los o por para su sus tu tus un una y con que se mi mis te",
    "en": "a an the of to in on at for and or but with your my our is it we you",
    "pt": "a o as os de da do em no na e ou um uma com que se seu sua para por",
    "fr": "a à au de du des le la les l un une et ou en dans pour par que se ton ta tes votre",
}
_SMALL = set(_SMALL_WORDS.get(BRAND.get("language", "en")[:2], "").split())


def _script_words(p):
    """Words of line p as written in script.json, punctuation attached (edge-tts word timings drop it)."""
    import json
    try:
        txt = json.load(open(os.path.join(WORK, "script.json")))["lines"][p]
    except Exception:
        return None
    return [w for w in re.split(r"\s+", txt.replace("...", "… ").replace("…", "… ")) if re.search(r"\w", w)]


def auto_caps(tl, lines, max_words=4, max_chars=22):
    """Build caption groups from words.json + script.json: uppercase, break after punctuation or at
    max_words/max_chars, and never end a group on a small word (en, tu, de...). Returns
    [(line_key, [(TEXT, word_index), ...]), ...]. Still read the result: hand-edit any break that reads badly."""
    from .timeline import _norm
    out = []
    for p in lines:
        vw = tl.VW[p]
        sw = _script_words(p) or []
        # align script words (with punctuation) to timed words by normalised text, in order
        shown, j = [], 0
        for w, *_r in vw:
            disp = w
            for jj in range(j, min(j + 3, len(sw))):
                if _norm(sw[jj]) == _norm(w):
                    disp = sw[jj].replace("…", "...").strip(); j = jj + 1
                    break
            shown.append(disp.upper())
        grp, chars = [], 0
        for k, W in enumerate(shown):
            if grp and (len(grp) >= max_words or chars + len(W) > max_chars):
                carry = []
                while len(grp) > 1 and _norm(grp[-1][0]) in _SMALL:
                    carry.insert(0, grp.pop())
                out.append((p, grp)); grp = carry; chars = sum(len(x[0]) + 1 for x in grp)
            grp.append((W, k)); chars += len(W) + 1
            if re.search(r"[,.;:?!]$|\.\.\.$", W):
                out.append((p, grp)); grp, chars = [], 0
        if grp:
            out.append((p, grp))
    # a lone trailing "." or ":" adds nothing on screen; keep ",", "?", "!" and "..."
    return [(p, [(re.sub(r"(?<!\.)[.:]$", "", w), k) for w, k in g]) for p, g in out]


class Captions:
    """Karaoke captions: one pill at y, the word being spoken highlighted and bounced.
    cuts: global times captions must clear (scene changes into the logo, an on-screen title, the URL...)."""

    def __init__(self, tl, caps, cuts=(), y=1495, size=60, maxw=1000, color=WHITE, active=ACCENT, hold=0.5):
        self.tl, self.caps, self.y, self.size, self.maxw = tl, caps, y, size, maxw
        self.color, self.active = color, active
        self._cw = {}
        self.spans = []
        for k, (p, ws) in enumerate(caps):
            t0 = tl.GW(p, ws[0][1]) - 0.04
            nxt = tl.GW(caps[k + 1][0], caps[k + 1][1][0][1]) - 0.04 if k + 1 < len(caps) else 1e9
            t1 = min(nxt, tl.GE(p, ws[-1][1]) + hold)
            for b in cuts:
                if t0 < b:
                    t1 = min(t1, b - 0.05)
            if t1 > t0 + 0.1:
                self.spans.append((t0, t1, p, ws))

    def word(self, txt, active):
        k = (txt, active)
        if k not in self._cw:
            self._cw[k] = text(txt, self.size, self.active if active else self.color, "Black")
        return self._cw[k]

    def draw(self, arr, t):
        tl = self.tl
        for t0, t1, p, ws in self.spans:
            if not (t0 <= t < t1):
                continue
            act = None
            for txt, i in ws:
                if tl.GW(p, i) - 0.04 <= t:
                    act = i
            imgs = [self.word(txt, i == act) for txt, i in ws]
            gap = 16
            tw = sum(im.width for im in imgs) + gap * (len(imgs) - 1); th = max(im.height for im in imgs)
            padx, pady = 34, 18
            W_, H_ = tw + 2 * padx, th + 2 * pady
            card = patch(W_ + 40, H_ + 40, lambda d, ss: d.rounded_rectangle(
                [20 * ss, 20 * ss, (20 + W_) * ss, (20 + H_) * ss], radius=26 * ss, fill=BG + (220,),
                outline=(255, 255, 255, 40), width=2 * ss))
            x = 20 + padx
            for (txt, i), im in zip(ws, imgs):
                yo = -6 * math.sin(math.pi * clamp((t - tl.GW(p, i) + 0.04) / 0.18)) if i == act else 0
                card.alpha_composite(im, (int(x), int(20 + pady + (th - im.height) / 2 + yo))); x += im.width + gap
            sc = min(1.0, self.maxw / card.width)
            pin = clamp((t - t0) / 0.12)
            F = Frame(arr)
            F.put(mk(card, OW / 2, self.y), s=sc * (0.88 + 0.12 * e_back(pin)), a=pin * (1 - clamp((t - t1 + 0.08) / 0.08)))
            return np.asarray(F.im.convert("RGB"))
        return arr


def fade_out(a, t, end, dur=0.45, color=BG):
    if t > end - dur:
        u = clamp((end - t) / dur)
        a = (a.astype(np.float32) * u + np.array(color, np.float32) * (1 - u)).astype(np.uint8)
    return a


# ---------------------------------------------------------------- render
def _worker(render_t, args):
    k, f0, f1, outp = args
    proc = subprocess.Popen([FFMPEG, "-loglevel", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24",
                             "-s", f"{OW}x{OH}", "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-preset", "medium",
                             "-crf", "15", "-pix_fmt", "yuv420p", outp], stdin=subprocess.PIPE)
    for f in range(f0, f1):
        proc.stdin.write(np.ascontiguousarray(render_t(f / FPS)).tobytes())
    proc.stdin.close(); proc.wait()
    return outp


def render_video(render_t, end, tag):
    import multiprocessing as mp
    os.makedirs(os.path.join(WORK, "out"), exist_ok=True)
    N = int(round(end * FPS)); nproc = max(2, (os.cpu_count() or 4) - 1); step = math.ceil(N / nproc)
    chunks = [(k, k * step, min(N, (k + 1) * step), os.path.join(WORK, f"out/{tag}_seg_{k:02d}.mp4"))
              for k in range(nproc) if k * step < N]
    with mp.Pool(len(chunks)) as pool:
        segs = pool.map(functools.partial(_worker, render_t), chunks)
    lst = os.path.join(WORK, f"out/{tag}_segs.txt")
    with open(lst, "w") as fh:
        for s in segs:
            fh.write(f"file '{os.path.basename(s)}'\n")
    outp = os.path.join(WORK, f"out/{tag}_noaudio.mp4")
    subprocess.run([FFMPEG, "-loglevel", "error", "-y", "-f", "concat", "-safe", "0", "-i", lst, "-c", "copy", outp], check=True)
    for s in segs:
        os.remove(s)
    os.remove(lst)
    return outp


def sheet(paths, dest, cols=6, scale=0.25):
    """Tile stills into one labelled image, so a whole video can be reviewed in one Read."""
    from .core import font
    from PIL import ImageDraw
    ims = [Image.open(p).convert("RGB") for p in paths]
    w, h = int(OW * scale), int(OH * scale)
    rows = math.ceil(len(ims) / cols)
    M = Image.new("RGB", (cols * (w + 8), rows * (h + 34)), (30, 30, 30))
    d = ImageDraw.Draw(M)
    for k, (p, im) in enumerate(zip(paths, ims)):
        x, y = (k % cols) * (w + 8), (k // cols) * (h + 34)
        M.paste(im.resize((w, h), Image.LANCZOS), (x, y + 30))
        d.text((x + 6, y + 4), os.path.basename(p)[6:-4] + " s", font=font(22, "Bold"), fill=(255, 220, 0))
    M.save(dest)
    return dest


def smoke(render_t, end, tl=None, n=14, seed=1):
    """Render frames in random order, including every transition midpoint. Catches scene code that relies on an
    earlier frame having filled a cache or a global: in `full`, each worker starts mid-video."""
    import random
    rnd = random.Random(seed)
    ts = [rnd.uniform(0, end - 1e-3) for _ in range(n)]
    if tl is not None:
        ts += [s for _, s in tl.SCN[1:]]
    rnd.shuffle(ts)
    import multiprocessing as mp
    # one fresh process per frame (maxtasksperchild=1): exactly the cold-cache state a render worker starts in
    with mp.Pool(min(len(ts), max(2, (os.cpu_count() or 4) - 1)), maxtasksperchild=1) as pool:
        shapes = pool.map(functools.partial(_shape_of, render_t), ts, chunksize=1)
    for t, (shape, dt) in zip(ts, shapes):
        assert shape == (OH, OW, 3) and dt == "uint8", f"bad frame at {t:.2f}: {shape} {dt}"
    print(f"smoke ok: {len(ts)} frames, each in a fresh process")


def _shape_of(render_t, t):
    a = render_t(t)
    return a.shape, str(a.dtype)


def cli(render_t, end, tl=None):
    """Standard entrypoint for scenes.py:
        stills <t> [<t> ...]     -> out/still_<t>.png + out/sheet.png (all of them tiled, labelled)
        smoke                    -> random-order frames + transitions (run before `full`)
        full <tag>               -> out/<tag>_noaudio.mp4"""
    os.makedirs(os.path.join(WORK, "out"), exist_ok=True)
    mode = sys.argv[1] if len(sys.argv) > 1 else ""
    if mode == "stills":
        paths = []
        for tt in [float(x) for x in sys.argv[2:]]:
            p = os.path.join(WORK, f"out/still_{tt:05.2f}.png")
            Image.fromarray(render_t(tt)).save(p); paths.append(p)
        if paths:
            print(sheet(paths, os.path.join(WORK, "out/sheet.png")))
        return
    if mode == "smoke":
        return smoke(render_t, end, tl)
    if mode == "full" and len(sys.argv) > 2:
        smoke(render_t, end, tl, n=6)
        print(render_video(render_t, end, sys.argv[2]))
        return
    sys.exit(cli.__doc__)


def mux(video, audio, dest):
    """Mux video + wav, loudness-normalised for social (-14 LUFS, -1.5 dBTP), AAC 192k, faststart."""
    subprocess.run([FFMPEG, "-hide_banner", "-loglevel", "error", "-y", "-i", video, "-i", audio, "-map", "0:v", "-map", "1:a",
                    "-c:v", "copy", "-af", "loudnorm=I=-14:TP=-1.5:LRA=11", "-ar", "48000", "-c:a", "aac", "-b:a", "192k",
                    "-movflags", "+faststart", "-shortest", dest], check=True)
    return dest
