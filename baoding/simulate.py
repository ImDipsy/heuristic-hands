"""A fresh controller and sensor stream for every release."""

from functools import lru_cache
from runpy import run_path

import mujoco as mj
import numpy as np

from .metrics import score
from .scene import HZ, ROOT, build, release

model = lru_cache(None)(build)


def draw(seed):
    if seed == 0:
        return np.zeros(3), 0.0, 42.0
    rng = np.random.default_rng(seed)
    return rng.uniform(-1, 1, 3) * 3, rng.uniform(-1, 1) * 5, rng.uniform(41, 43)


class Pinky:
    """Expose only the two time-aligned, delayed encoder readings."""

    def __init__(self, seed, trajectory):
        self.q = trajectory
        self.rng = np.random.default_rng([int(seed), 0x52EF19])
        self.bias = self.rng.normal(0, 0.0005, 2)
        self.sampled = -1
        self.reads = 0

    def __getitem__(self, joint):
        if joint not in (16, 19):
            raise IndexError(joint)
        if self.sampled != self.tick:
            delay = int(self.rng.integers(1, 4))
            if self.tick < delay:
                raise ValueError("Insufficient encoder history")
            measured = self.q[self.tick - delay, [16, 19]]
            self.frame = np.round(
                measured + (self.bias + self.rng.normal(0, 0.001, 2)), 3
            )
            self.sampled = self.tick
            self.reads += 1
        return float(self.frame[0 if joint == 16 else 1])


def simulate(name, seed, seconds=60):
    if name not in ("clock", "pinky"):
        raise ValueError(name)
    m = model()
    d = mj.MjData(m)
    release(m, d, *draw(seed))
    p = run_path(str(ROOT / (name + ".py")))["p"]
    length = seconds * HZ
    q = np.empty((length + 1, m.nq))
    q[0] = d.qpos
    touch = np.zeros((length, 2), bool)
    depth = np.zeros(length)
    good = np.zeros(length, bool)
    sensor = Pinky(seed, q)
    first = m.ngeom - 2
    for t in range(length):
        sensor.tick = t
        d.ctrl[:] = p(t if name == "clock" else sensor)
        mj.mj_step(m, d)
        q[t + 1] = d.qpos
        if d.ncon:
            depth[t] = max(0.0, -d.contact.dist.min())
            for (a, b), dist in zip(d.contact.geom, d.contact.dist):
                if dist <= 0 and min(a, b) < first <= max(a, b):
                    touch[t, max(a, b) - first] = True
        good[t] = not d.warning.number.any() and abs(d.time - (t + 1) / HZ) < 1e-7
    result = score(q, touch, depth, good, HZ, seconds)
    return dict(result, reads=sensor.reads), q
