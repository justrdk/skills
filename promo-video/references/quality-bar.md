# Quality bar

These videos came from two the user loved ("amazing, you killed it"). Every new video has to match them, on a
new idea. Before storyboarding, **look at both sheets** in `gallery/`, then read the code of the scenes closest
to what you're planning. The sheets use a fictional brand and stand-in screens; with real footage the product
scenes should look better than these, never worse.

| file | what it is |
| --- | --- |
| `gallery/campaign-45s.jpg` | 44 s campaign, code in `examples/campaign-45s/` |
| `gallery/stories-18s.jpg` | 18 s Stories cut, code in `examples/stories-18s/` |

To watch one move: `new.sh $W $SK/examples/brand campaign-45s`, then in `$W` run `standin.py`, `audio.py`,
`scenes.py full cap`.

## What the user rejected on the way there

- A slideshow: "needs more life".
- A robotic offline voice and plain motion: "too robotic, you can surprise me more".

## Technique index (grep the function, read only that)

| technique | where |
| --- | --- |
| Phone flooded with notifications: vibration, stacking depth, racing badge, camera creep | campaign `sc_hook` |
| Implosion into a calendar that fills itself, chip by chip, with a live counter | campaign `sc_fill` |
| Logo moment: halo, build, burst, ring, eyebrow label | campaign `sc_logo` |
| One object morphing through a story: typed URL, share cards, phone, taps, request arriving | campaign `sc_link` |
| Three options as a card deck, each with its own animated illustration, ending in a triptych | campaign `sc_modes` |
| Laptop tour: camera keyframes per spoken word, glow on UI rects, chips, toasts, flash on cuts | campaign `sc_lap` |
| Animated mock dashboard when there's no footage for a feature | campaign `analytics_content` |
| Tagline with a drawn underline; grid with an empty "you" slot that zooms into the CTA | campaign `sc_brand`, `sc_cta` |
| A room in perspective whose walls fly away | stories `sc_hook` |
| Elements from the hook converging into the logo | stories `sc_logo` |
| Patient phone with changing state, map arc, request card | stories `sc_book` |
| Illustrated video call with a chip that flips on each word | stories `sc_call` |

## A video is not finished until all of these are true

1. The first 1.5 s shows the viewer's problem or a surprise, not a logo or a title card.
2. At least one set piece built for this video's idea (like the self-filling calendar or the flying walls).
   Stacked text and cards on a background is a slideshow.
3. Every spoken noun or verb that matters has a visual event within 0.1 s of it.
4. No stretch longer than 1.5 s with nothing moving but background drift.
5. Real product on screen for at least a fifth of the runtime, when a product UI exists.
6. Objects carry over between scenes where possible (morph, converge, zoom into) instead of fade-to-new.
7. Every visual event has a sound; the music builds, drops on the brand name and resolves.
8. Every still could be a poster: nothing clipped, overlapping by accident, or under the captions.

## Critique pass

After the first full set of stills, review them as a skeptical viewer who has seen the gallery: name the three
weakest scenes and why, rebuild them, and render again. Do this at least once before the full render. When the
harness has subagents, have a fresh one do the critique with only the new sheet, the gallery and this file.
