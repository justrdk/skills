# mvlib API cheat sheet

`from mvlib import *` gives everything in core. Canvas `OW×OH = 1080×1920`, `FPS = 30`. A scene function
takes local time `t` (seconds since the scene started) and returns an RGB `np.uint8` array of shape `(OH, OW, 3)`.

## Brand and palette

`BRAND` is the parsed brand.json; `brand_path(p)` resolves kit-relative paths. RGB tuples from its colours:
`PRIMARY`, `PRIMARY_LIGHT`, `PRIMARY_DARK`, `PRIMARY_DEEP`, `ACCENT`, `BG`, `BG_TOP`, `SURFACE`, `INK` (= BG),
plus `WHITE`, `SL50…SL950`, `AMBER`, `EMER`, `RED`.

## Easing and time

- `prog(t, t0, d)` gives 0→1 over [t0, t0+d].
- `e_out`, `e_in`, `e_inout`, `e_back(p, s)`.
- `pop(t, t0, d=.45, s=2.2)` returns `(scale, alpha)` for an overshoot arrival.
- `pulse(t, t0, d, amt)` is a scale bump. `idle(t, amp, period, phase)` is a sine float.
- `lerp(a, b, u)`, `clamp(v)`.

## Compositing

```python
F = Frame(ink_bg(t))                 # or Frame(rgb_array) / Frame(PIL image)
L = mk(img, cx, cy)                  # a layer: RGBA image centred at (cx, cy)
F.put(L, dx, dy, s=1, rot=0, a=1, anchor=None, crop=None)   # crop=(x0,y0,x1,y1) as fractions, for wipe reveals
F.over(img, x, y)                    # raw paste at top-left
return np.asarray(F.im.convert("RGB"))
```

## Shapes and effects (all draw into a Frame)

- `ring(F, cx, cy, r, width, color, a)`, `disc(...)`, `sparkle(F, cx, cy, r, color, a, rot)`
- `burst(F, cx, cy, t, t0, n, dist, color)`: sparkle burst. `ripple(F, cx, cy, t, t0)`: tap ripple.
- `glow_box(F, (x0,y0,x1,y1), color, a)`: neon outline. `sheen(F, L, p)`: light sweep across a layer.
- `particles(F, t, n=28)`: floating dust. `ink_bg(t, glows=((x,y),(x,y)), grid=True)`: the house background.
- `patch(w, h, fn)`: draw with `fn(ImageDraw, ss)` at 2× and get back an anti-aliased RGBA. Use it for
  custom vector shapes.

## Type and UI

- `text(txt, size, color, weight="Black", fam="ui"|"display"|"mono", alpha=255, track=0)` returns a
  cached RGBA image. Weights: Light, Regular, Medium, SemiBold, Bold, Black.
- `rrect(w, h, r, fill, outline=None, ow=0, shadow=0, shadow_a=150, grad=(c0, c1))`: cards, buttons, glass.
  The image is larger than w×h by the shadow padding: `pad = (img.width - w) // 2`.
- `pill(txt, size, bg, fg, pad=(40, 18), icon=None)`: chips and buttons. `icon="check"` draws a vector tick
  (the fonts have no ✓). `check_mark(size, color)` gives the tick alone.
- `missing_glyphs(txt, fam)` lists characters a font can't draw. `text()` warns automatically.
- `rgb(F)` returns the frame as an RGB array (the usual last line of a scene).

## Logo

`draw_logo(F, cx, cy, height, t, t0=0, beat=(), a=1, s=1, word=True)`: the mark pops in at `t0`, then the name
cascades (only without a logo file, or for an icon-only mark). `beat=(t1, ...)` adds pulses.

## Product on a 3D laptop

```python
content = clip_frame("conf", idx)            # CW×CH (1728×1080) RGB frame from assets/clips/conf/
arr, H = laptop(base_im, content, t, cam=((fx, fy), zoom), rot=(-7, -4), center=(540, 860), lw=980)
pts = screen_poly(H, (x0, y0, x1, y1))       # content-space rect -> screen polygon
arr = poly_glow(arr, pts, PRIMARY_LIGHT, a)         # highlight a UI element
cam = cam_at(T, [(t0, (1000, 520), 1.05), (t1, (1040, 330), 1.5), (t2, (1040, 330), 1.5), (t3, (980, 520), 1.4)])
```

`cam_at(T, keys)` eases between keyframes `(time, (fx, fy), zoom)`. Repeat a key to hold it.

## Blocks (`from mvlib.blocks import *`)

- `phone_body(w=640, h=1180, screen=None)` returns `(image, pad)`: a bezel with a dynamic island. Pass your own
  screen image, or get the brand lock screen.
- `notif_card(title, body, when="now")`: a generic glass message notification. `badge(n)`: red counter.
- `toast(txt)`: a green success pill with a vector check.
- `pin_glyph(size, col)`, `loc_pin(F, x, y, label, t, t0)` (drops in with a ground ripple and a label),
  `ground_ripple(F, x, y, r, col, a)`.
- `dashed_arc(F, p0, p1, bend, u, t)`: marching-dot arc drawn up to fraction u. It returns the head point.
- `avatar(initials, size)`: a round initials avatar.
- `recolor(arr, box, c_from, c_to, c_other)`: re-tint a region of a footage frame, keeping anti-aliased text
  (for example, to make a tab look selected). `overwrite_text(arr, box, txt, size)`: paint over and rewrite a
  label. Use both on a `.copy()` of `clip_frame(...)`, in content coordinates.

`cam` is a content-space focus point plus zoom. You can also draw a CW×CH mock screen (PIL) and pass it as
`content`. For phones: `body, pad = phone_body(screen=Image.fromarray(clip_frame("book", idx)))`.

## Timeline, captions, render

```python
TL = Timeline(PL, SCN, END); GW, GE, LW, ST, NX = TL.GW, TL.GE, TL.LW, TL.ST, TL.NX
GW("p10", "week"); GW("p5", 3); GW("p9", "your#2")      # word index or word text (nth match)
CAPS = auto_caps(TL, ["p1", "p2", ...])                      # then hand-edit awkward breaks
CAP = Captions(TL, CAPS, cuts=(ST["logo"], ...))
frame_at = compose(TL, FN, TRANS)                            # TRANS = {"scene": ("fade"|"flash"|"zoom"|"zoomout"|"push_left"|"push_up"|"cut", half_width)}
def render_t(t): a = frame_at(t); a = CAP.draw(a, t) if CAPTIONS else a; return fade_out(a, t, END)
if __name__ == "__main__": cli(render_t, END)
```

`zoom_arr(arr, z, cx, cy)` and `mblur(arr, k, axis)` are available for camera shakes and whip pans.

## Sound (`from mvlib.sfx import *`)

- `add(buf, sig, t, gain)` places a sound. `N = int(END * SR)`.
- Voice: `vo = place_vo(TL, N)`.
- SFX: `s_pop(f0, f1, d)`, `s_tap()`, `s_ding(notes, gap, d)`, `s_msg(freq)`, `s_whoosh(d, lo, hi, peak)`,
  `s_shimmer(base, n, step)`, `s_impact(d)`, `s_riser(d)`, `s_buzz(d)`, `s_pen(d)`.
- Synthesis: `ks(freq, d, bright)` (pluck), `pad(freqs, d)`, `kick()`, `clap()`, `hat()`, `midi(n)`.
- Music: `tension(out, t0, t1, bpm, root)`, `groove(out, t0, t1, prog=D_MAJOR, bpm=104, drums, gain)`,
  `final_chord(out, t)`, `PLUCK_SCALE`, `fade_tail(x, END)`.
- Output: `write_mixes(vo, fx, mus)` writes out/audio_music.wav and out/audio_nomusic.wav. `levels(tl=S.TL)`
  prints music vs voice for each spoken line.
