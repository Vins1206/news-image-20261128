# news-image-20261128

[![make.fun · news-image-20261128](https://make.fun/badge/news-image-20261128.svg)](https://make.fun/bounty/news-image-20261128?utm_source=github&utm_medium=readme&utm_campaign=news-image-20261128)
[![make.fun rank](https://make.fun/badge/news-image-20261128/Vins1206/news-image-20261128/rank.svg)](https://make.fun/bounty/news-image-20261128/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=news-image-20261128)
[![make.fun reward](https://make.fun/badge/news-image-20261128/Vins1206/news-image-20261128/reward.svg)](https://make.fun/bounty/news-image-20261128?utm_source=github&utm_medium=readme&utm_campaign=news-image-20261128)

A single picture of the world's news on **Saturday 28 November 2026**,
drawn from scratch by a small Python program. The front page is headed
"THE WORLD TODAY" and dated, with a big dusk scene for the lead story
and five more stories below it — six in all, from six different parts
of the world.

What the picture shows:

- **Kunar, Afghanistan (the lead):** a depot blast next to a school in
  Asadabad. Seven pupils were killed and about ninety-nine people hurt.
- **Ukraine:** Russia claims 1,246 Ukrainian drones were shot down in
  one night, and Kyiv offers a ceasefire on the Black Sea.
- **Riyadh:** Saudi air defences shoot down a Houthi cruise missile
  aimed at the capital.
- **Taiwan:** people vote in local elections across 22 cities and
  counties, with a referendum on nuclear power, while 33 Chinese
  warplanes and eight warships operate nearby.
- **Victoria, Australia:** Labor loses power after twelve years, and
  Jess Wilson is set to become the state's first popularly elected
  woman premier.
- **Kenya:** doomsday preacher Paul Mackenzie is found guilty over
  the deaths of 123 followers.

## How it is drawn

`main.py` is pure Python 3.13 with no third-party packages: a little
canvas class, a stroke lettering set drawn from line segments, value
noise and fractal smoke for texture, and a hand-rolled PNG writer.
There is no network access, no clock and no randomness, so repeated
runs produce identical bytes.

## Run it

```sh
python3 main.py
```

The program writes a 1024 by 1024 PNG to `/output/entry.png`. Set
`MAKEFUN_OUTPUT_DIR` to choose a different folder.

## Licence

MIT — see [LICENSE](LICENSE).
