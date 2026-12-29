<h1 align="center">Heuristic Hands</h1>

<p align="center">Wuji Hand 2.1 · Tiny controllers in MuJoCo</p>

<p align="center">
  <a href="figures/demo.mp4"><img src="figures/hands.gif" width="100%" alt="Pinky rotates two balls while Paced flips a die with nine stops. Clock and Lite then show ball rotation and continuous flips."></a>
</p>

<p align="center">
  <a href="figures/demo.mp4">Watch all four controllers · 12 s</a> ·
  <a href="baoding/README.md">Baoding Balls</a> ·
  <a href="dice/README.md">Dice Flip</a> ·
  <a href="REPRODUCE.md">Reproduce</a>
</p>

**Clock and Lite use just 315 bytes of Python combined.** Both drive 20 joints using time alone. Pinky adds feedback from two little-finger joints. Paced varies the timing to pause between flips.

Byte counts include all controller parameters, timing logic and decoding.

| Controller | Task | Success rate |
|:---|:---|---:|
| [Clock · 144 B](baoding/clock.py) | Balls · 60 s | **95.51%** (489/512) |
| [Pinky · 208 B](baoding/pinky.py) | Balls · 60 s | **98.63%** (505/512) |
| [Lite · 171 B](dice/lite.py) | [Continuous flips](dice/README.md#continuous-flips) · 6 s | **96.48%** (247/256) |
| [Paced · 218 B](dice/paced.py) | [9 ordered stops](dice/README.md#paced-flips) · 6 s | **89.84%** (230/256) |

**Dice scoring.** Lite requires continuous flipping with no fixed face order. Paced adds nine stops in a fixed sequence, each held for at least 120 ms, ending on 3.

All tests use held-out starts in MuJoCo. Clock and Pinky share 512 starts. The dice scores use separate sets of 256 starts.

## Quick Start

Run from the project root on macOS or Linux. The CPU evaluator runs without a display.

```sh
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python run.py lite
```

Try `python run.py clock`, `python run.py pinky` or `python run.py paced`. To check the published records without installing MuJoCo, run `python3 verify.py`.

Tested on macOS arm64 with `Python 3.12.16`, `MuJoCo 3.15.0` and `NumPy 2.2.6`.

## Acknowledgments

Inspired by [Jiayi Weng’s pen-spinning controller](https://github.com/Trinkle23897/beating-neural-nets/tree/main/unitree), [Lixin Xu’s 103-byte rotation controller](https://x.com/davidxulixin/status/2137312305897746728), [Miles Cranmer’s 154-byte MNIST classifier](https://x.com/MilesCranmer/status/2137236204248764563) and [MyoSuite’s Baoding task](https://myosuite.readthedocs.io/en/latest/suite.html).

[MIT license](LICENSE) · [Wuji Hand model and license](assets/wuji/README.md)
