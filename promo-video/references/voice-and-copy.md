# Voice and copy

- Write for the ear, in the brand's language and form of address. Short lines, one idea each. Split a line
  wherever a new visual starts: each key in `script.json` is a separate TTS call and timeline anchor.
- `...` makes a real pause, a comma a short one.
- About 2.3-2.6 words per second at rate +5%: roughly 100 words for 44 s, 30-35 for a 15-20 s Stories cut.
- A question makes a strong hook. Close with a brand line, then one call to action.

## Pronunciation

Run `check.py` on every take. When a word comes out wrong:

- Spell URLs the way they're said ("acme dot com", "acme punto com").
- Add a pause before a word that gets clipped.
- Rephrase sound-alikes; drop accents that change how a brand name is read.
- Spell out numbers that read back wrong.

Whisper often mishears invented brand names even when the audio is right; listen before rewriting. Record fixes
that worked in the brand kit's `guide.md`.
