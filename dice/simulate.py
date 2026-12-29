from dataclasses import dataclass

import mujoco as mj
import numpy as np

from .metrics import judge
from .scene import HZ, LEN, START, SUB, build


@dataclass
class Drop:
    pos: np.ndarray
    yaw: float


def draw(seed=None, wide=False):
    a = np.zeros(4) if seed is None else np.random.default_rng(seed).uniform(-1, 1, 4)
    a *= 2 if wide else 1
    return Drop(START + a[:3] * 0.003, float(a[3] * np.deg2rad(5)))


class Simulator:
    def __init__(self, subdivisions=1):
        if subdivisions not in (1, 2):
            raise ValueError("only 2 ms or 1 ms physics")
        self.m = build()
        self.subdivisions = subdivisions
        self.m.opt.timestep /= subdivisions
        self.d = mj.MjData(self.m)
        self.g = self.m.geom("die_geom").id

    def run(self, p, drop, static=False):
        m, d = self.m, self.d
        u = np.asarray(
            [p(0 if static else t, float(drop.pos[2]), 0) for t in range(HZ * LEN)],
            dtype=float,
        )
        lo, hi = m.actuator_ctrlrange.T
        if (
            u.shape != (HZ * LEN, m.nu)
            or not np.isfinite(u).all()
            or np.any((u < lo) | (u > hi))
        ):
            raise ValueError("invalid absolute joint targets")
        mj.mj_resetData(m, d)
        d.qpos[-7:-4] = drop.pos
        d.qpos[-4:] = np.cos(drop.yaw / 2), 0.0, 0.0, np.sin(drop.yaw / 2)
        steps = SUB * self.subdivisions
        q = np.empty((len(u) * steps + 1, m.nq))
        q[0] = d.qpos
        touch = np.zeros(len(q) - 1, dtype=bool)
        deepest = 0.0
        self.peak_body, self.peak_ms = "", None
        for i in range(len(touch)):
            if i % steps == 0:
                d.ctrl[:] = u[i // steps]
            mj.mj_step(m, d)
            q[i + 1] = d.qpos
            if d.ncon:
                geom = d.contact.geom
                dist = d.contact.dist
                hit = (geom[:, 0] == self.g) | (geom[:, 1] == self.g)
                if hit.any():
                    delta = dist[hit].min()
                    if delta <= 0:
                        touch[i] = True
                        if delta < deepest:
                            deepest = delta
                            pair = geom[hit][dist[hit].argmin()]
                            other = pair[0] if pair[1] == self.g else pair[1]
                            self.peak_body = m.body(m.geom_bodyid[other]).name
                            self.peak_ms = i * 2 // self.subdivisions
        stable = not d.warning.number.any() and np.isfinite(d.qvel).all()
        if self.subdivisions == 2:
            # Resolution diagnostic only. Preserve the common 2 ms evaluation grid.
            q = q[::2]
            touch = touch.reshape(-1, 2).any(axis=1)
        return judge(q, touch, -deepest * 1000, stable), q, touch
