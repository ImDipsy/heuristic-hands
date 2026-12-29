<h1 align="center">Heuristic Hands</h1>

<p align="center">Wuji Hand 2.1 · Tiny controllers in MuJoCo</p>

<p align="center">
  <a href="figures/demo.mp4"><img src="figures/hands.gif" width="100%" alt="Clock rotates two balls while Lite tumbles a colored die. Both use time alone."></a>
</p>

<p align="center">
  <a href="figures/demo.mp4">Watch all four controllers · 12 s</a> ·
  <a href="baoding/README.md">Baoding Balls</a> ·
  <a href="dice/README.md">Dice Flip</a> ·
  <a href="REPRODUCE.md">Reproduce</a>
</p>

**315 bytes of Python. Two dexterous manipulation tasks.**

Clock and Lite use time alone to control all 20 joints. Pinky adds 64 bytes to Clock and adjusts the timing using two little-finger joint angles.

Byte counts include all controller parameters, timing logic and decoding.

| Controller | Task | Success rate |
|:---|:---|---:|
| [Clock · 144 B](baoding/clock.py) | Balls · 60 s | **95.51%** (489/512) |
| [Pinky · 208 B](baoding/pinky.py) | Balls · 60 s | **98.63%** (505/512) |
| [Lite · 171 B](dice/lite.py) | Continuous flips · 6 s | **96.48%** (247/256) |

All rates use held-out starts in simulation. Clock and Pinky share the same 512 starts.

**Bonus · [Paced flips, 218 B](dice/README.md#paced-flips)** — Watch the die make nine stops in a fixed order in the first six seconds of the [video](figures/demo.mp4).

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
