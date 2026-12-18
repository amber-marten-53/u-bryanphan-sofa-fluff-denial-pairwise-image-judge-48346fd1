# Nothing Happened

A golden retriever sits proudly on the rug in front of the sofa — collar straight, chin up,
eyes politely looking elsewhere — while an exploded back cushion erupts into a cloud of white
fluff behind him. Cotton tufts sit on his ears and shoulder. He has no idea how that happened.

[![make.fun entry](https://make.fun/badge/u-bryanphan-sofa-fluff-denial-pairwise-image-judge-48346fd1.svg)](https://make.fun/bounty/u-bryanphan-sofa-fluff-denial-pairwise-image-judge-48346fd1)
[![rank](https://make.fun/badge/u-bryanphan-sofa-fluff-denial-pairwise-image-judge-48346fd1/amber-marten-53/u-bryanphan-sofa-fluff-denial-pairwise-image-judge-48346fd1/rank.svg)](https://make.fun/bounty/u-bryanphan-sofa-fluff-denial-pairwise-image-judge-48346fd1)
[![reward](https://make.fun/badge/u-bryanphan-sofa-fluff-denial-pairwise-image-judge-48346fd1/amber-marten-53/u-bryanphan-sofa-fluff-denial-pairwise-image-judge-48346fd1/reward.svg)](https://make.fun/bounty/u-bryanphan-sofa-fluff-denial-pairwise-image-judge-48346fd1)

## Run

```sh
python3 -P -s main.py        # writes /output/entry.png (1024x1024 PNG)
```

No dependencies: the rasteriser, shading and PNG encoder are in `main.py`, using only the
Python standard library. It runs in about four seconds and is deterministic: the same run writes
the same bytes.

## How it is drawn

- a warm wall, framed paw-print picture, wooden floor, oval rug and a teal sofa whose right
  cushion has burst open, exposing a bent spring and torn fabric;
- layered anti-aliased ellipses, capsules and polygons, with gradients, soft outlines and
  shaded puffs for the stuffing;
- the golden retriever in front, with a red collar and paw-print tag, cream muzzle and chest,
  floppy ears, a smug closed smile and eyes glancing innocently away;
- cotton tufts resting on his ear and back to tie him to the scene.

## Licence

MIT — see `LICENSE`.
