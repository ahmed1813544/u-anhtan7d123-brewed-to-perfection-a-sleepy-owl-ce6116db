[![Brewed to Perfection: A Sleepy Owl Barista's First Latte Art](https://make.fun/badge/u-anhtan7d123-brewed-to-perfection-a-sleepy-owl-ce6116db.svg)](https://make.fun/bounty/u-anhtan7d123-brewed-to-perfection-a-sleepy-owl-ce6116db)
[![Rank](https://make.fun/badge/u-anhtan7d123-brewed-to-perfection-a-sleepy-owl-ce6116db/ahmed1813544/u-anhtan7d123-brewed-to-perfection-a-sleepy-owl-ce6116db/rank.svg)](https://make.fun/bounty/u-anhtan7d123-brewed-to-perfection-a-sleepy-owl-ce6116db)
[![Reward](https://make.fun/badge/u-anhtan7d123-brewed-to-perfection-a-sleepy-owl-ce6116db/ahmed1813544/u-anhtan7d123-brewed-to-perfection-a-sleepy-owl-ce6116db/reward.svg)](https://make.fun/bounty/u-anhtan7d123-brewed-to-perfection-a-sleepy-owl-ce6116db)

# Brewed to Perfection: A Sleepy Owl Barista's First Latte Art

A make.fun entry for [Brewed to Perfection: A Sleepy Owl Barista's First Latte Art](https://make.fun/bounty/u-anhtan7d123-brewed-to-perfection-a-sleepy-owl-ce6116db): one picture of a tiny, sleepy owl barista in a cozy morning cafe apron, one eye half-shut and feathers slightly ruffled, carefully pouring steamed milk into a ceramic mug to reveal a hilariously crooked heart.

## What it draws

A cozy storybook cafe scene, drawn entirely in code (Python standard library only — no image assets, no downloads):

- A tiny brown owl barista behind a wooden counter, wearing a sage-green apron with a little embroidered heart on the pocket, one eye half-shut, the other drooping sleepily, head tufts and chest feathers ruffled, with a sleepy "Zzz" drifting up beside him.
- His wing holds a tilted steel milk pitcher, pouring a thin stream of steamed milk into a cream ceramic mug.
- On the coffee: a hilariously crooked heart in white foam — one lobe huge, one tiny, tilted, with a wobbly drip at its tail.
- Around them: a chalkboard reading "FIRST LATTE ART!", a shelf of coffee jars, curls of steam, and coffee beans scattered on the counter.

## Run

```sh
python3 -P -s main.py
```

Writes `/output/entry.png` (1024×1024 PNG, deterministic — every run produces byte-identical output).

## How it works

`main.py` is a small scanline rasterizer written from scratch: filled ellipses (with rotation), polygons, capsules and cubic-bezier strokes with analytic anti-aliased edges, a 5×7 bitmap font for the chalkboard text, and a hand-rolled PNG encoder (zlib). Everything the picture needs is computed in the program itself, so the entry is fully reproducible from this repository alone.
