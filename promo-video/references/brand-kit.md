# Brand kit

A `video-brand/` folder in the app's repo, versioned with the product.

```
video-brand/
  brand.json
  guide.md
  logo.svg          # or .png with transparency; light enough to read on a dark background
```

## brand.json

```json
{
  "name": "Acme",
  "language": "es",
  "url": "acme.com",
  "cta": { "headline": ["Create your", "account."], "button": "Sign up  →", "url": "acme.com" },
  "colors": { "primary": "#0079ba", "accent": "#99d4f4", "background": "#020817" },
  "fonts": { "ui": "Geist", "display": "Fraunces" },
  "logo": "logo.svg",
  "logo_includes_name": true,
  "voice": { "name": "es-MX-DaliaNeural", "rate": "+5%" },
  "footage": "../public/demo",
  "tts_approved": false
}
```

Only `name`, `language` and `cta` are needed by the starter template.

- `colors`: also `primary_light`, `primary_dark`, `primary_deep` (derived from `primary` if absent). Blocks and
  captions draw white text, so `background` must be dark. Copy hex values from the product's design tokens.
- `fonts`: a bundled family (`Geist`, `Fraunces`, `GeistMono`) or a `.ttf`/`.otf` path relative to the kit.
- `logo`: omit it to set the name in the display font. `logo_includes_name: false` for an icon-only mark, so
  the name is drawn next to it.
- `voice`: any edge-tts voice (`~/.cache/promo-video/venv/bin/edge-tts --list-voices`). `script.json` can
  override `voice` and `rate` for one video.
- `footage`: folder of screen recordings, relative to the kit.

## guide.md

Audience(s) and current campaign focus; tone and how to address the viewer; the claims allowed and where they
come from; things never to say; brand tagline; pronunciation fixes; known footage moments (file, start,
duration, what it shows, UI coordinates); what the user liked or rejected in earlier videos. Update it after
each video.
