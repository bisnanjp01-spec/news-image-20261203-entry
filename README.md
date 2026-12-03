# The World in One Day — Thursday 3 December 2026

[![news-image-20261203](https://make.fun/badge/news-image-20261203.svg)](https://make.fun/competitions/news-image-20261203)
[![rank](https://make.fun/badge/news-image-20261203/bisnanjp01-spec/news-image-20261203-entry/rank.svg)](https://make.fun/competitions/news-image-20261203)
[![reward](https://make.fun/badge/news-image-20261203/bisnanjp01-spec/news-image-20261203-entry/reward.svg)](https://make.fun/competitions/news-image-20261203)

## What this is

A broadsheet front page that sums up Thursday 3 December 2026 in a single
1024×1024 image: **47 stories, 10 regions, 15 fields, 13 scenes** — plus a
world map marking 10 places and a UTC timeline of the day.

Every story carries a headline, a one-line fact and its date. Stories are
only dated 3 December when they happened or were first reported that day:
Warren Buffett's death is dated 1 December inside its story and in the
"Earlier" line of the timeline strip, while the tributes and the FT review
are the 3 December news.

## Inside the page

- **Masthead** — title, the date check ("Thursday 3 December 2026") and the
  counts: 47 stories, 10 regions, 15 fields, 13 scenes.
- **Lead story** — Russian strikes kill at least 17 across Ukraine, with a
  large drawn scene of the Kharkiv bus station strike.
- **Five columns, 15 labelled fields** — War & Conflict, Diplomacy,
  US Politics, Markets & Finance, Energy, Technology & AI, Space,
  Law & Justice, Migration, Climate & Weather, Health & Science, Sport,
  Culture & Obituaries, Crime, World Politics.
- **13 drawn scenes** — Kharkiv, the Hormuz LNG carrier, the Mauritania
  boat rescue, the California storm, chess in Geneva, the SpaceX booster,
  the Nigeria village aftermath, the Riyadh drone intercept, the Buffett
  tribute, Kim meeting Xi in Beijing, rain on the Gaza shelters, Arctic
  defence in Greenland, and a New Zealand hedgehog's record 4 km scamper.
- **World map** — 10 places marked: Kyiv, Kharkiv, Hormuz, Riyadh,
  Mauritania, Gaza, Beijing, Geneva, Los Angeles, New Delhi.
- **UTC timeline** — the day from 00:00 to 24:00 UTC with the major beats,
  plus the date check and the 1 December Buffett note.

## How it is built

`main.py` uses the Python standard library only — no installs, no network,
no clock, no randomness. It draws every pixel itself (including a hand-made
5×7 bitmap font) and encodes the PNG with `zlib`. All story data is
hardcoded, so two runs write byte-identical files.

Run it with:

```sh
MAKEFUN_OUTPUT_DIR=/tmp/out python3 main.py
```

It writes one file, `$MAKEFUN_OUTPUT_DIR/entry.png` (1024×1024, under
1 MiB). It runs in under a second on one CPU.

## Files

- `main.py` — the whole generator (renderer, font, scenes, map, layout).
- `README.md` — this file.
- `LICENSE` — MIT.
- `.makefun/owner.json` — payout wallet.

## License

MIT — see `LICENSE`.
