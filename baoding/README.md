# Baoding Balls

Keep two free balls circling in the palm for a minute. The controllers share four poses, each with 20 joint targets. Only **Pinky** can change the timing after the motion starts.

| Controller | 60 s success | 95% Wilson interval |
| --- | ---: | ---: |
| [Clock · 144 B](clock.py) | 489/512 (95.51%) | 93.35–96.99% |
| [Pinky · 208 B](pinky.py) | 505/512 (98.63%) | 97.21–99.34% |

[Trial records](../results/baoding/trials.csv) · [Split checks](../REPRODUCE.md) · [Video](../figures/demo.mp4)

## How the timing works

Clock takes an integer step every 2 ms. It holds the first two poses for 124 and 70 ms on startup. Each subsequent pose lasts 148 ms. A four-pose cycle typically exchanges the balls once.

Pinky uses the same startup. On later cycles, 72 ms into the second pose, it samples two little-finger angles in radians. If `MCP + DIP / 8 < 0.211`, it ends that pose at 82 ms instead of 148 ms. The controller never reads the ball positions. Both controllers rely on the model's joint position servos.

The [sensor simulation](simulate.py) draws one delay of 2, 4 or 6 ms per reading. It adds a fixed Gaussian offset per joint per trial (SD 0.0005 rad), independent sample noise (SD 0.001 rad), then rounds to 0.001 rad. These are simulation assumptions. The command clock is ideal.

## Run from the project root

```sh
python run.py clock
python run.py pinky --seed 5927607605915811
```

The second command reproduces the validation example in the video. At 0.710 s, the two readings give 0.256 + (−0.380)/8 = 0.2085 rad. That triggers an early switch. The ball trails and rotation scores are computed outside the policy.

## What counts as a pass?

Two 40 mm, 21 g balls start 41–43 mm apart above the palm. The midpoint varies by ±3 mm on each axis and the connecting line by ±5°. The fixed wrist tilts by −0.08 rad. The hand retains its original contact settings. The balls use friction 0.58 and a 7 ms contact time constant.

The [scorer](metrics.py) tracks the signed rotation of the line joining the centers in the palm plane. Reverse motion cancels forward motion. A pass requires all of the following.

- At least 30 net clockwise turns in 60 s, 0.15 in every sliding second and 0.5 in every sliding two seconds.
- Both centers above 3 mm and within 85 mm of the grasp center, with more than 24 mm of planar separation.
- Neither ball out of hand contact for more than 200 ms. No solver warnings, time discontinuities or nonfinite states.

[Project overview](../README.md)
