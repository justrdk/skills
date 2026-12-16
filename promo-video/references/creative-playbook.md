# Creative playbook

## What makes these videos good

- A human-sounding voice, with visuals landing on the exact words.
- Real product on screen. Recordings beat illustrations.
- A story with tension and payoff, not a feature list.
- Every moment moving: nothing sits still for more than about 1.5 s (idle float, parallax, particles, glow drift).
- Sound design: every visual event has a sound and the music has an arc.
- The logo builds itself on a beat drop.

## Story arc (30-45 s)

| beat    | time   | job                                 | example device                                        |
| ------- | ------ | ----------------------------------- | ----------------------------------------------------- |
| Hook    | 0-5 s  | name the viewer and their pain      | lock screen flooding with messages, badge racing      |
| Turn    | ~1.5 s | "what if..." payoff                 | the mess implodes into a tidy view that fills itself  |
| Brand   | ~1.5 s | logo build + music drop             | impact + shimmer on the name                          |
| How     | 5-7 s  | the mechanism, concrete             | typed URL, phone tap, request arrives                 |
| Pillars | 5-7 s  | three things to remember            | a 3-card deck, each with its own mini-animation       |
| Proof   | 8-11 s | real product                        | laptop or phone playing recordings, camera pushes in  |
| Line    | ~3 s   | brand line, breathing room          | logo + tagline over a music breakdown                 |
| CTA     | 6-8 s  | one action, one URL                 | an empty "you" slot that fills, button tap            |

Adapt it, don't copy it. Use a new hook device every video: a question, a bold statement, a "POV:", a
before/after split, a countdown, a day-in-the-life clock. A Stories cut keeps hook, brand, one proof and CTA.

## Motion

- Each change lands within 0.1 s of the word that names it; show it slightly early.
- `pop`/`e_back` for arrivals, `e_out` for moves, `e_inout` for camera, `pulse` for emphasis, `idle` for life.
- Stagger groups by 40-90 ms.
- A transition between every scene (half-width 0.12-0.3 s).
- On the laptop: push to the element being named, hold, pull back. Two or three pushes per scene at most.
- Hold the final URL 0.5-1 s with only the button moving.

## Captions

Karaoke, uppercase, 2-4 words per group, broken at punctuation (`auto_caps`; tidy by hand). Clear them with
`cuts` on the logo build, on-screen titles that repeat the words, and the final URL.

## Sound

- Music arc: tension in the hook, riser, plucks on the payoff pops, riser, drop on the brand name (`groove`),
  breakdown pad under the tagline, groove back for the CTA, `final_chord`. Default D major at 104 BPM: change
  key, tempo or progression per video.
- SFX: `s_msg`+`s_buzz` notifications, `s_pop` arrivals, `s_whoosh` transitions, `s_tap` clicks, `s_ding`
  success, `s_impact`+`s_shimmer` logo, `s_riser` before reveals. Gains 0.08-0.45.
- Never mask the brand name, URL or numbers. Final loudness -14 LUFS (`mux` does it).

The full-size versions of these arcs are in `examples/`; see `quality-bar.md`.
