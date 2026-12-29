"""Score complete trajectories in the palm frame."""

import numpy as np

from .scene import MIDDLE, R


def series(q):
    # Work in the fixed palm-aligned plane, after undoing the small wrist tilt.
    a = np.einsum("ti,ij->tj", q[:, 20:23], R)
    b = np.einsum("ti,ij->tj", q[:, 27:30], R)
    delta = a - b
    line = delta[:, 0] + 1j * delta[:, 1]
    step = -np.angle(line[1:] * np.conj(line[:-1])) / (2 * np.pi)
    rev = np.r_[0.0, np.cumsum(step)]
    return a, b, rev


def worst_gap(touches):
    return int(np.diff(np.flatnonzero(np.r_[True, touches, True])).max() - 1)


def score(q, touch, pen, good, hz, seconds):
    steps = int(hz * seconds)
    a, b, rev = series(q[: steps + 1])
    low = min(a[:, 2].min(), b[:, 2].min())
    origin = MIDDLE - [0, 0, 0.019]
    reach = max(np.linalg.norm(x - origin, axis=1).max() for x in (a, b))
    gap = np.linalg.norm((a - b)[:, :2], axis=1).min()
    worst = max(worst_gap(t) for t in touch[:steps].T) / hz
    minimum = (rev[hz:] - rev[:-hz]).min()
    minimum2 = (rev[2 * hz :] - rev[: -2 * hz]).min()
    backward = -np.minimum(0.0, np.diff(rev)).sum()
    tests = {
        "solver": good[:steps].all() and np.isfinite(q[: steps + 1]).all(),
        "in_hand": low > 0.003 and reach < 0.085 and worst <= 0.2,
        "separation": gap > 0.024,
        "continuous": minimum >= 0.15 and minimum2 >= 0.5,
        "turns": rev[-1] >= seconds * 0.5,
    }
    failed = [k for k, v in tests.items() if not v]
    return dict(
        seconds=seconds,
        passed=int(not failed),
        failed="|".join(failed),
        turns=round(float(rev[-1]), 6),
        backward=round(float(backward), 5),
        worst_1s=round(float(minimum), 6),
        worst_2s=round(float(minimum2), 6),
        min_z_mm=round(low * 1e3, 4),
        max_reach_mm=round(reach * 1e3, 4),
        min_separation_mm=round(gap * 1e3, 4),
        max_contact_gap_ms=round(worst * 1e3, 2),
        max_penetration_mm=round(pen[:steps].max() * 1e3, 5),
        contact_amber=round(touch[:steps, 0].mean(), 5),
        contact_azure=round(touch[:steps, 1].mean(), 5),
    )
