"""Check the exact face sequence and settling windows."""

import numpy as np

from .metrics import HZ, NORMALS, face_events

GOAL = [1, 3, 6, 4, 1, 3, 6, 4, 1, 3]
WINDOW = 60
MIN_UP = 0.90
ANG_MAX = 1.5
SPEED_MAX = 0.05


def projection(q):
    w, x, y, z = q[:, -4:].T
    up = np.stack(
        [2 * (x * z - w * y), 2 * (y * z + w * x), 1 - 2 * (x * x + y * y)], 1
    )
    return np.einsum("ij,kj->ik", up, NORMALS)


def prof(q, window=WINDOW):
    """For each window start return a sustained face or 0, angular and linear path rates."""
    u = q[:, -4:]
    a = projection(q)
    faces = np.where(a.max(1) >= MIN_UP, a.argmax(1) + 1, 0)
    valid = faces[:-window].copy()
    jumps = np.r_[0, np.cumsum(faces[:-1] != faces[1:])]
    valid[jumps[window:] != jumps[:-window]] = 0

    def rate(dx):
        r = np.r_[0, np.cumsum(dx)]
        return (r[window:] - r[:-window]) * HZ / window

    ang = rate(np.arccos(np.minimum(1, np.abs(np.sum(u[1:] * u[:-1], 1)))) * 2)
    speed = rate(np.linalg.norm(np.diff(q[:, -7:-4], axis=0), axis=1))
    return valid, ang, speed


def stops(q):
    """Each span is a contiguous run of qualifying windows including their full lengths."""
    f, av, v = prof(q)
    active = np.where((av <= ANG_MAX) & (v <= SPEED_MAX), f, 0)
    starts = np.flatnonzero(np.r_[True, active[1:] != active[:-1]])
    return [
        (int(l), int(r - 1 + WINDOW), int(active[l]))
        for l, r in zip(starts, np.r_[starts[1:], len(active)])
        if active[l]
    ]


def events(q):
    hits = face_events(q[:, -4:])
    spans = stops(q)
    out = []
    for i, (idx, face, adj) in enumerate(hits):
        # Backdate the event's domain only to its first qualifying sample.
        begin = idx - 14
        end = hits[i + 1][0] - 14 if i + 1 < len(hits) else len(q)
        parts = [(a, b) for a, b, k in spans if k == face and begin <= a <= b < end]
        a, b = max(parts, key=lambda x: x[1] - x[0], default=(None, None))
        out.append(
            {
                "face": face,
                "confirmed": idx,
                "adjacent": adj,
                "begin": a,
                "end": b,
                "hold_ms": 0 if a is None else 2 * (b - a),
                "spans": parts,
            }
        )
    return out


def label(q, success):
    ev = events(q)
    seq = [a["face"] for a in ev]
    exact = seq == GOAL
    end = bool(
        ev
        and ev[-1]["face"] == GOAL[-1]
        and ev[-1]["spans"]
        and ev[-1]["spans"][-1][1] == len(q) - 1
    )
    matched = [
        i < len(ev) and ev[i]["face"] == f and bool(ev[i]["hold_ms"])
        for i, f in enumerate(GOAL)
        if i
    ]
    n = sum(matched)
    # No credit for skipped faces or extra excursions in the strict all-nine result.
    return {
        "route": int(exact),
        "end_3": int(end),
        "ordered_holds": n,
        "paused_changes": sum(a["adjacent"] and a["hold_ms"] > 0 for a in ev),
        "holds_ms": "|".join(str(a["hold_ms"]) for a in ev[1:]),
        "strict": int(success and exact and end and n == len(GOAL) - 1),
    }
