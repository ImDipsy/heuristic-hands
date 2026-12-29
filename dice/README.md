# Dice Flip

Catch a falling die and keep it tumbling across the palm for six seconds. Both programs use time alone. The face labels in the [video](../figures/demo.mp4) come from the recorded trajectory.

## Continuous flips

[Lite · 171 B](lite.py) cycles through six poses, each held for 100 ms. Its [original test](../results/dice/lite/trials.csv) passed **247/256 (96.48%)** with a 95% Wilson interval of 93.46–98.14%. The standard demonstration makes 11 adjacent face changes and 2.65 net turns. A face change can reverse a previous one, so the two counts measure different things.

## Paced flips

<p align="center">
  <a href="../figures/demo.mp4"><img src="../figures/paced.gif" width="440" alt="Paced pauses on 3, 6, 4 and 1 before ending on 3."></a>
</p>

[Paced · 218 B](paced.py) holds each pose for a different duration, then stops cycling on the final pose. The demo follows **1 → 3 → 6 → 4 → 1 → 3 → 6 → 4 → 1 → 3**. Its first eight stops last a median of 217 ms. The pauses happen in simulation. The video plays at normal speed.

We drew a [second set of 256 starts](../results/dice/paced/trials.csv) for a paired comparison. The two columns use the same seeds with different perturbation magnitudes.

| Measurement | Standard | Double perturbation |
| --- | ---: | ---: |
| Lite, continuous task | 245/256 (95.70%) | 249/256 (97.27%) |
| Paced, continuous task | 244/256 (95.31%) | 214/256 (83.59%) |
| Paced, exact sequence and all nine holds | 230/256 (89.84%) | 185/256 (72.27%) |

The strict score also requires a settled final 3. A [hold](holds.py) needs 120 ms on the same face, an upward component of at least 0.90, at most 0.18 rad of angular travel and at most 6 mm of center travel. Paced cannot choose an arbitrary target face or correct a missed flip.

## Run from the project root

```sh
python run.py lite
python run.py paced
python run.py lite --benchmark --paired --jobs 4
```

## What counts as a pass?

The die is a 48 mm rounded cube with 7 mm corner radius and mass 32 g. Face 1 starts up. The center varies by ±3 mm per axis and yaw by ±5°. The hand receives commands at 50 Hz and the [scorer](metrics.py) runs at 500 Hz.

- Accumulate at least two net turns about the horizontal Y axis. Each two-second block must contribute at least 0.25 turns in the overall direction, including at least 0.125 in the last second.
- Confirm at least eight adjacent top-face changes and four distinct faces. A new top face needs 30 ms with its upward component at least 0.84.
- Stay within 70 mm of the horizontal reference point and between 8 and 140 mm high. Limit contact gaps to 150 ms and penetration to 8 mm. Require contact during the last 100 ms and a stable simulation.

For a minimal illustration of why spinning and tumbling differ, run [the free-cube example](../examples/die_rotation.py).

[Reproduction guide](../REPRODUCE.md) · [Project overview](../README.md)
