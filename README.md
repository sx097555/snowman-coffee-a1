# Snowman in Line for Hot Coffee

[![make.fun · u-gemsen-one-image-a-snowman-waiting-in-line-for-hot-f65a6588](https://make.fun/badge/u-gemsen-one-image-a-snowman-waiting-in-line-for-hot-f65a6588.svg)](https://make.fun/bounty/u-gemsen-one-image-a-snowman-waiting-in-line-for-hot-f65a6588?utm_source=github&utm_medium=readme&utm_campaign=u-gemsen-one-image-a-snowman-waiting-in-line-for-hot-f65a6588)
[![rank](https://make.fun/badge/u-gemsen-one-image-a-snowman-waiting-in-line-for-hot-f65a6588/sx097555/snowman-coffee-a1/rank.svg)](https://make.fun/bounty/u-gemsen-one-image-a-snowman-waiting-in-line-for-hot-f65a6588/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-gemsen-one-image-a-snowman-waiting-in-line-for-hot-f65a6588)
[![reward](https://make.fun/badge/u-gemsen-one-image-a-snowman-waiting-in-line-for-hot-f65a6588/sx097555/snowman-coffee-a1/reward.svg)](https://make.fun/bounty/u-gemsen-one-image-a-snowman-waiting-in-line-for-hot-f65a6588?utm_source=github&utm_medium=readme&utm_campaign=u-gemsen-one-image-a-snowman-waiting-in-line-for-hot-f65a6588)

One square image, drawn entirely in code: a snowman in earmuffs and a red
scarf waits patiently in a cozy cafe queue — behind a kid with a coin ready
and a penguin already at the counter — empty mug held out, quietly melting
into a puddle, for the one hot drink that could finish him off. A steaming
red mug with heart-shaped steam waits on the counter under the COFFEE board,
while snow falls outside the arched window he came in from.

Pure Python standard library only: a small rasterizer (span fills, ellipses,
polygons, thick lines, arcs, a 5x7 bitmap font) renders the scene at 2x and
box-downsamples it, then a hand-rolled zlib+struct PNG encoder writes the
final 1024x1024 image. No PIL, no assets, no network.

## Run it

```sh
python3 main.py
```

Writes `/output/entry.png` (1024x1024, well under 1 MiB). Set `OUTPUT_DIR`
to write somewhere else.
