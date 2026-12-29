"""Protocol v1. Independent of the controller and search, evaluated at 500 Hz."""

from math import sqrt

import numpy as np

HZ = 500
# World-space normals for the six painted faces in identity orientation.
# Number order 1...6. Opposite pairs sum to seven.
NORMALS = np.array([(0, 0, 1), (0, 1, 0), (1, 0, 0), (-1, 0, 0), (0, -1, 0), (0, 0, -1)])


def increments(quat):
    """World +Y angular integral, with shortest-arc quaternion sign correction."""
    q = np.asarray(quat)
    w, x, y, z = q.T
    dot = np.sum(q[:-1] * q[1:], axis=1)
    yrot = y[1:] * w[:-1] - w[1:] * y[:-1] + x[1:] * z[:-1] - z[1:] * x[:-1]
    half = np.arccos(np.clip(abs(dot), 0.0, 1.0))
    return np.copysign(1.0, dot) * yrot / (np.pi * np.sinc(half / np.pi))


def face_events(quat):
    """Confirm an upward face after 15 consecutive frames, count adjacent changes only."""
    w, x, y, z = quat.T
    local_up = np.stack((2 * (x * z - w * y), 2 * (y * z + w * x), 1 - 2 * (x * x + y * y)), axis=1)
    dots = np.einsum("ti,ki->tk", local_up, NORMALS)
    raw = np.where(dots.max(1) >= 0.84, 1 + dots.argmax(1), 0)
    starts = np.flatnonzero(np.r_[True, raw[1:] != raw[:-1]])
    lengths = np.diff(np.r_[starts, len(raw)])
    prev = 0
    events = []
    for i, n in zip(starts, lengths):
        now = int(raw[i])
        if n >= 15 and now and now != prev:
            events.append((int(i + 14), now, bool(prev and now + prev != 7)))
            prev = now
    return events


def gap_ms(touch):
    hit = np.flatnonzero(touch)
    if not len(hit):
        return len(touch) * 2
    return int((np.diff(np.r_[hit, len(touch)]).max() - 1) * 2)


def judge(q, touch, depth_mm, stable=True):
    """The first q row is the reset pose, all others are post-step."""
    if len(q) != len(touch) + 1 or len(touch) != 6 * HZ:
        raise ValueError("expected exactly 6 s")
    pos = q[:, -7:-4]
    quat = q[:, -4:]
    d = increments(quat)
    signed = d.sum()
    direction = 1 if signed >= 0 else -1
    windows = d.reshape(3, 2 * HZ).sum(1) * direction
    tail = direction * d[-HZ:].sum()
    events = face_events(quat)
    changes = sum(e[2] for e in events)
    colors = len({e[1] for e in events})
    radius = np.linalg.norm(pos[:, :2] - [-0.10, 0], axis=1).max() * 1000
    low, high = pos[:, 2].min() * 1000, pos[:, 2].max() * 1000
    gap = gap_ms(touch)
    checks = {
        "unstable": stable and np.isfinite(q).all(),
        "deep_contact": depth_mm <= 8,
        "escaped": radius < 70 and low > 8 and high < 140,
        "lost_contact": touch.any() and touch[-50:].any() and gap <= 150,
        "short": abs(signed) >= 2,
        "interrupted": min(windows) >= 0.25 and tail >= 0.125,
        "few_changes": changes >= 8,
        "few_faces": colors >= 4,
    }
    errors = [key for key, val in checks.items() if not val]
    return {
        "success": int(not errors),
        "failure": errors[0] if errors else "",
        "all_failures": "|".join(errors),
        "kept": int(all(list(checks.values())[:4])),
        "net_turns": abs(signed),
        "signed_y": signed,
        "first_2s": windows[0],
        "mid_2s": windows[1],
        "final_2s": windows[2],
        "last_s": tail,
        "changes": changes,
        "unique_faces": colors,
        "sequence": "-".join(str(e[1]) for e in events),
        "radius_mm": radius,
        "min_z_mm": low,
        "max_z_mm": high,
        "max_gap_ms": gap,
        "contact_fraction": touch.mean(),
        "depth_mm": depth_mm,
    }


def wilson(wins, n):
    if n <= 0:
        raise ValueError("no trials")
    z = 1.959963984540054
    p = wins / n
    center = p + z * z / (2 * n)
    margin = z * sqrt(p * (1 - p) / n + z * z / (4 * n * n))
    return tuple(np.clip(np.array([center - margin, center + margin]) / (1 + z * z / n), 0, 1))
