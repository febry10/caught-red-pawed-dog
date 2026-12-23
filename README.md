# Caught Red-Pawed: The Guilty Dog Christmas Picture

[![make.fun · u-ikancesi-caught-red-pawed-the-guilty-dog-christmas-a75b797d](https://make.fun/badge/u-ikancesi-caught-red-pawed-the-guilty-dog-christmas-a75b797d.svg)](https://make.fun/bounty/u-ikancesi-caught-red-pawed-the-guilty-dog-christmas-a75b797d?utm_source=github&utm_medium=readme&utm_campaign=u-ikancesi-caught-red-pawed-the-guilty-dog-christmas-a75b797d)
[![rank](https://make.fun/badge/u-ikancesi-caught-red-pawed-the-guilty-dog-christmas-a75b797d/febry10/caught-red-pawed-dog/rank.svg)](https://make.fun/bounty/u-ikancesi-caught-red-pawed-the-guilty-dog-christmas-a75b797d/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-ikancesi-caught-red-pawed-the-guilty-dog-christmas-a75b797d)
[![reward](https://make.fun/badge/u-ikancesi-caught-red-pawed-the-guilty-dog-christmas-a75b797d/febry10/caught-red-pawed-dog/reward.svg)](https://make.fun/bounty/u-ikancesi-caught-red-pawed-the-guilty-dog-christmas-a75b797d?utm_source=github&utm_medium=readme&utm_campaign=u-ikancesi-caught-red-pawed-the-guilty-dog-christmas-a75b797d)

Entry for the make.fun bounty **"Caught Red-Pawed: The Guilty Dog Christmas
Picture Contest"** (`u-ikancesi-caught-red-pawed-the-guilty-dog-christmas-a75b797d`).
See the bounty: https://make.fun/bounty/u-ikancesi-caught-red-pawed-the-guilty-dog-christmas-a75b797d

## The picture

One funny picture: a big-eyed golden dog caught red-handed beside a ruined
Christmas dinner, trying to look innocent.

- The dog sits front and centre, huge in frame: wide eyes glancing sideways
  at the mess, uneven raised eyebrows, a sheepish open-mouth grin, gravy
  smeared on its chin — and one paw raised onto the table, still clutching
  a drumstick with a bite taken out of it.
- Behind it, the ruined dinner: the roast turkey knocked on its side on its
  platter (legs in the air), cranberry sauce splattered across the table
  and dripping onto the cloth, a gravy puddle, an upturned empty plate,
  a tipped wine glass, a knocked-over candle, mashed potato dollops and
  scattered peas.
- On the floor: a broken plate, more cranberry, and a flung Santa hat.
- A leaning Christmas tree with ornaments, a snowy window, string lights,
  and the speech bubble: *"It wasn't me."*

## How to run

Pure Python 3.13 standard library only — no Pillow, no numpy, no network.
`main.py` contains its own PNG encoder (zlib + struct) and a small
vector-style scene renderer (shapes, gradients, shading), and writes one
image to `/output/entry.png` (1024×1024, well under the 1 MiB cap).

```sh
python3 main.py
```

The output is fully deterministic: fixed geometry, no randomness, no clock,
no network — two runs produce byte-identical PNGs.

## License

MIT — see `LICENSE`.
