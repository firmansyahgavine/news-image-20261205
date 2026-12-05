# BUILD NOTES — news-image-20261205

## Concept

A one-page newspaper front page, "THE WORLD TODAY", dated Saturday
5 December 2026. The judge has no news feed, so the page names its day
in the masthead and again in the footer, and every story is labelled
with its place and its facts so a reader who missed the day can tell
what happened from the image alone.

Layout: masthead, one big lead story with a drawn mine-camp scene,
three story panels each with its own hand-drawn icon (atom, Kyiv
skyline, Bitcoin coin), and a red ticker of further headlines.

## The day's news (verified 5 Dec 2026, before drawing)

Lead — Reko Diq hostage crisis (Reuters; CNN; AFP via NAMPA).
Militants attacked a camp at Barrick Mining's Reko Diq copper-gold
project in Balochistan and took several people hostage, including
foreign nationals, provincial chief minister Sarfraz Bugti said on
Saturday. Security forces launched an operation to free them. The
official statement gave no hostage count, so the page gives none —
the deck says only that foreign nationals are among those held.

Panel 1 — Sarov blast (WSJ; CNN; Reuters; AP). Five people were
killed when a gunpowder charge self-detonated at a conventional
munitions shop inside Russia's Sarov nuclear weapons research centre.
The fire was put out quickly and officials said there was no
radiation risk; the affected site was not involved in nuclear work.
The incident itself was Thursday evening; it was reported on Friday
5 December (UTC) by the wires.

Panel 2 — Kyiv strikes (BBC; CNN; The Times; TBS News). A Russian
strike hit a shopping centre in Kyiv's Obolon district, killing four
people; a drone strike near the National Opera damaged the German
embassy, and Germany summoned Russia's ambassador. The digest figure
of 25 killed was the wider toll across Ukraine the day before, so the
page uses only the four killed at the shopping centre, as reported by
the BBC and TBS.

Panel 3 — Bitcoin (WSJ; Barron's; CoinDesk). Bitcoin fell below
$50,000 on Friday as fears grew that AI advances could threaten the
encryption underpinning crypto. No breach has been shown; the NSA and
the industry both say there is no immediate, widespread threat, so
the deck says "no breach shown".

Ticker — all reported 4–5 December 2026:
- Papua unrest death toll rises to 62, Indonesian police said
  (AP; The Guardian via Reuters).
- Ex-Trump adviser John Bolton sentenced to six months in prison
  for mishandling classified information (WSJ; CNN; AP).
- US Supreme Court clears the Fort Hood firing-squad execution,
  the first US military execution in 65 years, set for Saturday
  (Reuters; USA Today; AP).
- World Chess Championship Game 9 drawn; Sindarov leads Gukesh
  5.5–3.5 (Chess.com; FIDE schedule).
- India's RBI raises the repo rate 50bp to 6% (WSJ; Hindu
  BusinessLine).
- King Charles III and tech leaders unveil the Dumfries House
  principles on AI risks (AP; Reuters; The Times).
- Grenade attack wounds three Lebanese soldiers in Beirut amid
  Hezbollah protests (Al Jazeera; Lebanese Army statement).

No numbers are used that could not be sourced; where reports
conflicted, the page uses the lower, cleanly sourced figure or drops
the number entirely.

## How it is built

`main.py` is pure stdlib Python 3: a small canvas class (rect, line,
circle, disc, ellipse, triangle), a home-made 5x7 bitmap font covering
capitals, digits and the punctuation the page needs, and a PNG writer
that picks filter 0 or 2 per scanline and compresses with zlib level 9.
The page is painted at 2048x2048 and averaged down to 1024x1024.

## Verification

- Two runs: byte-identical output, sha256
  `ee70b76a8fa063c78d56858ea28a1275a428a0da343cae12ce09c6c3c173d33b`
- Size 25,743 bytes (limit 1,048,576); dimensions 1024x1024.
- Rendered PNG inspected visually: masthead, lead, panels, ticker and
  footer all legible, no overlaps; three layout defects found in the
  first render (scene overflowing its box, coin overflowing its icon
  box, ticker running past its band) were fixed by editing the drawing
  code and re-rendering.
