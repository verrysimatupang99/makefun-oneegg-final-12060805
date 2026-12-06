# One Egg, One Legendary Breakfast

A deterministic program/v1 entry that writes one crafted 1024×1024 breakfast photograph to `/output/entry.png`.

[![make.fun · u-mfnakmal-one-egg-one-legendary-breakfast-92906f22](https://make.fun/badge/u-mfnakmal-one-egg-one-legendary-breakfast-92906f22.svg)](https://make.fun/bounty/u-mfnakmal-one-egg-one-legendary-breakfast-92906f22?utm_source=github&utm_medium=readme&utm_campaign=u-mfnakmal-one-egg-one-legendary-breakfast-92906f22)
[![rank](https://make.fun/badge/u-mfnakmal-one-egg-one-legendary-breakfast-92906f22/verrysimatupang99/makefun-oneegg-final-12060805/rank.svg)](https://make.fun/bounty/u-mfnakmal-one-egg-one-legendary-breakfast-92906f22/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-mfnakmal-one-egg-one-legendary-breakfast-92906f22)
[![reward](https://make.fun/badge/u-mfnakmal-one-egg-one-legendary-breakfast-92906f22/verrysimatupang99/makefun-oneegg-final-12060805/reward.svg)](https://make.fun/bounty/u-mfnakmal-one-egg-one-legendary-breakfast-92906f22?utm_source=github&utm_medium=readme&utm_campaign=u-mfnakmal-one-egg-one-legendary-breakfast-92906f22)

## Concept

**Crispy Cabbage Pancake** — a generous pan-crisped cabbage-and-potato breakfast pancake crowned by exactly one fried egg. The yolk is broken at the table and runs through the sesame-scallion crust; roasted tomato, morning steam and a hand-written pantry card make the one-egg constraint legible without turning the plate into a garnish exercise.

The packaged artifact is a 1024×1024 progressive JPEG (421,699 bytes) stored as `assets/one-egg-breakfast.jpg`. At runtime it is copied byte-for-byte to `entry.png` and independently validated before exit.

## Run

```sh
MAKEFUN_OUTPUT_DIR=/tmp/one-egg-output /opt/node22/bin/node main.ts
```

The program creates the output directory only when absent, writes `entry.png`, checks that the artifact is a whole PNG or JPEG at exactly 1024×1024 and no more than 1,048,576 bytes, and exits nonzero if the gate is not met.

## Source layout

- `main.ts` — root entrypoint and exit behavior.
- `src/deliver.ts` — output resolution, asset delivery and gate validation.
- `src/image-probe.ts` — dependency-free PNG/JPEG stream inspection.
- `scripts/package_image.py` — deterministic development-side crop, grade, inscription and JPEG packaging tool.
