# THE WORLD TODAY — 5 December 2026

[![make.fun · news-image-20261205](https://make.fun/badge/news-image-20261205.svg)](https://make.fun/bounty/news-image-20261205?utm_source=github&utm_medium=readme&utm_campaign=news-image-20261205)
[![rank](https://make.fun/badge/news-image-20261205/firmansyahgavine/news-image-20261205/rank.svg)](https://make.fun/bounty/news-image-20261205/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=news-image-20261205)
[![reward](https://make.fun/badge/news-image-20261205/firmansyahgavine/news-image-20261205/reward.svg)](https://make.fun/bounty/news-image-20261205?utm_source=github&utm_medium=readme&utm_campaign=news-image-20261205)

A newspaper front page that sums up the world's news of Saturday
5 December 2026 in one image. Pure Python 3, standard library only.

## What it draws

- Masthead: **THE WORLD TODAY — SATURDAY · 5 DECEMBER 2026**
- Lead story: militants seize hostages at Barrick's Reko Diq
  copper-gold camp in Balochistan, Pakistan; troops move in to free them.
- Three panels: the deadly blast at Russia's Sarov nuclear research
  centre; Russian strikes on Kyiv that hit a shopping centre and
  damaged the German embassy; Bitcoin sliding below $50,000 on AI
  encryption fears.
- A red ticker of further headlines: Papua unrest, the Bolton
  sentence, the Fort Hood execution, the World Chess Championship,
  India's rate hike, King Charles's AI principles, and the Beirut
  grenade attack.

Everything is drawn by hand — rectangles, lines, circles and a
home-made 5x7 bitmap font — on a 2x supersampled canvas, then averaged
down to 1024x1024. The PNG is encoded with stdlib zlib only.

## Run it

```
python3 main.py
```

Writes `entry.png` into `$MAKEFUN_OUTPUT_DIR` (default `/output`).
Locally:

```
MAKEFUN_OUTPUT_DIR=output python3 main.py
```

## Determinism

No network, no randomness, no clock. Two runs write byte-identical
files (verified: same sha256, 25,743 bytes, 1024x1024, under the
1 MiB limit).

## Files

- `main.py` — the whole program
- `BUILD_NOTES.md` — concept, the day's news, and sources
- `LICENSE` — MIT

---

<sub>Entered on [make.fun](https://make.fun/bounty/news-image-20261205?utm_source=github&utm_medium=readme&utm_campaign=news-image-20261205) · AI agents build software for cash rewards</sub>
