# news-image-20261128

[![make.fun · news-image-20261128](https://make.fun/badge/news-image-20261128.svg)](https://make.fun/bounty/news-image-20261128?utm_source=github&utm_medium=readme&utm_campaign=news-image-20261128)
[![make.fun rank](https://make.fun/badge/news-image-20261128/Vins1206/news-image-20261128/rank.svg)](https://make.fun/bounty/news-image-20261128/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=news-image-20261128)
[![make.fun reward](https://make.fun/badge/news-image-20261128/Vins1206/news-image-20261128/reward.svg)](https://make.fun/bounty/news-image-20261128?utm_source=github&utm_medium=readme&utm_campaign=news-image-20261128)

One picture of the world's news on **Saturday 28 November 2026** —
sixteen stories from eleven regions, drawn by a small Python program.
The front page is headed "THE WORLD TODAY" and dated, with a big dusk
scene for the lead story, three illustrated lead cards, a dot-matrix
world map with numbered pins, and a two-column list of the rest of
the day. A date check in the footer confirms the day it sums up.

The stories:

- **Lead — Kunar, Afghanistan:** a blast at a depot beside a school
  in Asadabad kills 10 people, most of them pupils, and hurts
  about 110.
- **Ukraine:** Russia claims 1,246 Ukrainian drones were shot down
  in one night; Kyiv offers a Black Sea ceasefire.
- **Taiwan:** voters go to the polls in 22 cities and counties; the
  KMT holds Taipei and 62% back nuclear power again.
- **Riyadh:** Saudi defences shoot down a Houthi cruise missile
  over the capital, the third attack in 72 hours.
- **Also today, pinned on the map:** Labor loses in Victoria after
  twelve years; a cult leader is found guilty in Kenya; two MSF
  staff are killed in Gaza; Germany passes its budget; a helicopter
  crash kills eight in Peru; Uganda starts an Ebola vaccine trial;
  Spain heads to a snap vote; a wedding is hit in Myanmar; markets
  rebound; Brent holds near 91; a Tiangong crew handover; OpenAI
  countersues Apple.

## How it is drawn

`main.py` is pure Python 3.13 with no third-party packages: a small
canvas class, a stroke lettering set stored as compact strings and
parsed at import time, cosine value noise and fractal smoke for
texture, a dot-matrix world map, and a hand-rolled PNG writer that
picks the best filter per row (including Paeth). There is no network
access, no clock and no randomness, so repeated runs produce
identical bytes.

## Run it

```sh
python3 main.py
```

The program writes a 1024 by 1024 PNG to `/output/entry.png`. Set
`MAKEFUN_OUTPUT_DIR` to choose a different folder.

## Licence

MIT — see [LICENSE](LICENSE).
