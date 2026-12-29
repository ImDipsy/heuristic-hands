"""Render four controller examples from fresh physics, with English annotations."""

import argparse
import zlib
from functools import lru_cache
from pathlib import Path

import imageio_ffmpeg as ff
import numpy as np
from PIL import Image, ImageDraw, ImageFont

import display
from baoding.metrics import series
from baoding.simulate import simulate as orbit
from dice.evaluate import simulate as tumble
from dice.holds import events

FPS = 30
BG, WHITE, MUTED = "#0d1625", "#f3f7fc", "#abc0d4"
MINT, GOLD = "#74ecd1", "#ffca78"
W, H = display.W, display.H
EXAMPLES = [
    ("pinky", "Pinky feedback", 208, 5927607605915811),
    ("paced", "Paced flips", 218, 0),
    ("clock", "Clock only", 144, 0),
    ("lite", "Continuous flips", 171, 0),
]


@lru_cache(None)
def font(size, bold=False):
    for path, idx in [
        ("/System/Library/Fonts/Avenir Next.ttc", 0 if bold else 2),
        ("DejaVuSans-Bold.ttf" if bold else "DejaVuSans.ttf", 0),
    ]:
        try:
            return ImageFont.truetype(path, size, index=idx)
        except OSError:
            pass
    return ImageFont.load_default(size=size)


def record(name, seed):
    if name in ("clock", "pinky"):
        _, q = orbit(name, seed, 6)
        orbit_count = series(q)[2]

        def read(i):
            return f"{orbit_count[i]:.2f} turns"
    else:
        _, q = tumble(name, seed)
        hits = events(q)

        def read(i):
            return [h["face"] for h in hits if h["confirmed"] <= i]

    return q, read


def frames(balls, q):
    m, opt, cam = display.display(balls)
    d = display.mj.MjData(m)
    with display.mj.Renderer(m, height=H, width=W) as renderer:
        for step in np.rint(np.linspace(0, len(q) - 1, 6 * FPS)).astype(int):
            yield step, display.frame(renderer, m, d, opt, cam, q[step])


def panel(name, title, size, seed):
    q, read = record(name, seed)
    balls = q.shape[1] == 34
    color = MINT if balls else GOLD
    # Render sequentially so only one graphics context is live at once.
    for step, img in frames(balls, q):
        canvas = Image.new("RGB", (W, 756), BG)
        canvas.paste(img, (0, 84))
        pen = ImageDraw.Draw(canvas)
        pen.text((36, 40), title, WHITE, font(40, True), anchor="lm")
        pen.text((W - 36, 40), f"{size} B", color, font(38, True), anchor="rm")
        value = read(step)
        if balls:
            pen.text((36, 716), "NET ROTATION", MUTED, font(22, True), anchor="lm")
            pen.text((W - 36, 716), value, color, font(32, True), anchor="rm")
        else:
            pen.text((36, 716), "TOP FACE", MUTED, font(22, True), anchor="lm")
            for j, face in enumerate(value):
                x = 210 + j * 47
                pen.rounded_rectangle(
                    (x, 695, x + 39, 736), 8, display.COLORS[face - 1]
                )
                pen.text(
                    (x + 20, 715),
                    str(face),
                    BG if face in (2, 4, 6) else WHITE,
                    font(26, True),
                    anchor="mm",
                )
        yield canvas


def render(out):
    if out.exists():
        raise FileExistsError(out)
    out.parent.mkdir(parents=True, exist_ok=True)
    stream = ff.write_frames(
        str(out),
        (1600, 900),
        fps=FPS,
        codec="libx264",
        macro_block_size=1,
        quality=None,
        output_params=["-crf", "17", "-movflags", "+faststart"],
    )
    stream.send(None)
    try:
        for left, right in [EXAMPLES[:2], EXAMPLES[2:]]:
            # Keep the left stream compressed while drawing the right panel.

            cached = [zlib.compress(f.tobytes(), 1) for f in panel(*left)]
            for i, im in enumerate(panel(*right)):
                base = Image.new("RGB", (1600, 900), BG)
                base.paste(
                    Image.frombytes("RGB", (W, 756), zlib.decompress(cached[i])),
                    (0, 86),
                )
                base.paste(im, (800, 86))
                pen = ImageDraw.Draw(base)
                pen.text(
                    (36, 45), "HEURISTIC HANDS", WHITE, font(28, True), anchor="lm"
                )
                pen.text(
                    (1564, 45),
                    "WUJI HAND 2.1    /    MuJoCo SIMULATION",
                    MUTED,
                    font(24, True),
                    anchor="rm",
                )
                pen.line((36, 86, 1564, 86), "#354556", 2)
                pen.line((799, 104, 799, 830), "#354556", 2)
                pen.text((36, 864), "BAODING BALLS", MINT, font(21, True), anchor="lm")
                pen.text((836, 864), "DICE FLIP", GOLD, font(21, True), anchor="lm")
                pen.text(
                    (1564, 864),
                    f"{6 * i / (FPS * 6 - 1):.1f} / 6.0 s",
                    MUTED,
                    font(22),
                    anchor="rm",
                )
                pen.line((0, 897, 1600 * (i + 1) / (FPS * 6), 897), MINT, 5)
                stream.send(base.tobytes())
    finally:
        stream.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("out", type=Path, nargs="?", default=Path("runs/demo.mp4"))
    render(parser.parse_args().out)
