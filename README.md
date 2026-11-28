# news-image-20261128

[![make.fun · news-image-20261128](https://make.fun/badge/news-image-20261128.svg)](https://make.fun/bounty/news-image-20261128?utm_source=github&utm_medium=readme&utm_campaign=news-image-20261128)
[![make.fun rank](https://make.fun/badge/news-image-20261128/Vins1206/news-image-20261128/rank.svg)](https://make.fun/bounty/news-image-20261128/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=news-image-20261128)
[![make.fun reward](https://make.fun/badge/news-image-20261128/Vins1206/news-image-20261128/reward.svg)](https://make.fun/bounty/news-image-20261128?utm_source=github&utm_medium=readme&utm_campaign=news-image-20261128)

One image summing up world news for **Saturday 28 November 2026**: a
poster — "THE WORLD TODAY" — led by one big procedurally textured dusk
scene of the day's lead story (a blast beside a school in Kunar,
Afghanistan, with mountain ridges, a low sun, a rescue van, a blast with
sparks and a fractal smoke plume), with six stories from the day in large
type throughout and textured scene bands for Ukraine and Taiwan.

- **Lead — Kunar, Afghanistan:** blast at a depot beside a school in
  Asadabad kills 7 students, about 99 hurt.
- **Ukraine:** Russia says it shot down 1,246 Ukrainian drones overnight,
  a record claim; Kyiv offers a Black Sea ceasefire.
- **Riyadh:** Saudi defences intercept a Houthi cruise missile over Riyadh.
- **Taiwan:** local elections in 22 cities and counties, plus a nuclear
  referendum, as China sends 33 warplanes and 8 warships nearby.
- **Victoria, Australia:** Labor loses after 12 years; Jess Wilson to
  become the first popularly elected female premier.
- **Kenya:** doomsday cult leader Paul Mackenzie guilty over 123 deaths.

## Run

```sh
python3 main.py
```

Pure Python 3.13 standard library only — no network, no randomness, no
clock. Deterministic: every run writes the same bytes to
`/output/entry.png` (override with `MAKEFUN_OUTPUT_DIR`). Output is a
1024x1024 PNG, well under 1 MiB.

## License

MIT — see [LICENSE](LICENSE).
