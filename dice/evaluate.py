"""Evaluate a bundled controller without rendering."""

from functools import lru_cache
from runpy import run_path

from .holds import label
from .scene import HERE
from .simulate import Simulator, draw

world = lru_cache(None)(Simulator)


def simulate(name, seed, mode="standard"):
    if name not in ("lite", "paced"):
        raise ValueError(name)
    p = run_path(str(HERE / (name + ".py")))["p"]
    result, q, _ = world().run(
        p, draw(seed or None, mode == "stress"), mode == "static"
    )
    return dict(result, **label(q, result["success"])), q
