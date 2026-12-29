"""Check file integrity and recount held-out outcomes. No simulator required."""

import argparse
import csv
import hashlib
import json
import math
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
RESULTS = ROOT / "results"
SIZES = {"clock": 144, "pinky": 208, "lite": 171, "paced": 218}


def check(test, message):
    if not test:
        raise ValueError(message)


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def rows(path):
    with path.open(newline="", encoding="utf-8") as stream:
        return list(csv.DictReader(stream))


def load(path):
    return json.loads(path.read_text(encoding="utf-8"))


def sums(path):
    return {line[66:]: line[:64] for line in path.read_text().splitlines()}


def trials(controller, cohort=None, mode="standard"):
    if controller in ("clock", "pinky"):
        path = RESULTS / "baoding/trials.csv"
    else:
        path = RESULTS / "dice" / (cohort or controller) / "trials.csv"
    return [
        r
        for r in rows(path)
        if r["controller"] == controller and r.get("mode", "standard") == mode
    ]


def unique(seen, values, count, name):
    check(
        len(values) == len(set(values)) == count,
        f"{name}: missing or duplicate entries",
    )
    check(seen.isdisjoint(values), f"{name}: split overlap")
    seen.update(values)


def rate(label, data, key):
    wins = sum(int(r[key]) for r in data)
    print(f"{label:24} {wins:3}/{len(data)}  {wins / len(data):.2%}")


def check_balls():
    base = RESULTS / "baoding/source"
    for key, h in sums(base / "locked.sha256").items():
        check(digest(base / key.removeprefix("data/")) == h, key)
    locked = sums(base / "controllers.sha256")
    for key, h in locked.items():
        if key.startswith(("data/old/", "wuji/")) or key in (
            "data/train.csv",
            "data/val.csv",
        ):
            path = ROOT / "assets" / key if key.startswith("wuji/") else base / key[5:]
            check(digest(path) == h, key)
    for name, original in (("clock", "clock.py"), ("pinky", "pair.py")):
        check(digest(ROOT / f"baoding/{name}.py") == locked[original], name)

    fields = ["dx_mm", "dy_mm", "dz_mm", "yaw_deg", "spacing_mm"]

    def point(r):
        return tuple(float(r[k]) for k in fields)

    ids, points = set(), set()
    for path in sorted((base / "old").glob("*.csv")):
        group = rows(path)
        ids.update(int(r["seed"]) for r in group)
        points.update(map(point, group))
    for i, (stage, count) in enumerate([("train", 128), ("val", 128), ("test", 512)]):
        group = rows(base / (stage + ".csv"))
        seeds = [int(r["seed"]) for r in group]
        check(all(s >> 50 == 4 + i for s in seeds), stage)
        unique(ids, seeds, count, stage)
        unique(points, list(map(point, group)), count, stage)
    for name in ("clock", "pinky"):
        data = trials(name)
        check([int(r["seed"]) for r in data] == seeds, name)
        for r, x in zip(data, group):
            check(
                point(r) == point(x)
                and r["seconds"] == "60"
                and r["passed"] == str(int(not r["failed"])),
                r["seed"],
            )
        rate("Baoding / " + name, data, "passed")


def check_dice():
    seen = set()
    for cohort, bits, n in (("lite", 39, 511), ("paced", 43, 564)):
        base = RESULTS / "dice" / cohort
        freeze = load(base / "freeze.json")
        test = load(base / "test.json")
        expected = test.get("lock_sha256", test.get("freeze_sha256"))
        check(
            digest(base / "freeze.json") == expected and freeze["utc"] <= test["utc"],
            cohort,
        )
        check(
            digest(base / "validation.json")
            == freeze["sha256"][
                ("v2/pace/" if cohort == "paced" else "v2/")
                + "evidence/validation.json"
            ],
            cohort,
        )
        splits = [
            [int(x) for x in (base / "train.txt").read_text().splitlines()],
            load(base / "validation.json")["seeds"],
            test["seeds"],
        ]
        for i, (seeds, count) in enumerate(zip(splits, (n, 80, 256))):
            unique(seen, seeds, count, cohort)
            check(all(s.bit_length() == bits + 1 + i for s in seeds), cohort)
        for filename, h in freeze["sha256"].items():
            if filename.startswith("assets/"):
                check(digest(ROOT / filename) == h, filename)
        for name in ["lite"] if cohort == "lite" else ["lite", "paced"]:
            sha = digest(ROOT / f"dice/{name}.py")
            key = (
                "v2/policies/wuji_lite.py"
                if name == "lite"
                else "v2/pace/policies/wuji_pace.py"
            )
            check(sha == freeze["sha256"][key], key)
            for mode in ("standard", "stress", "static"):
                data = trials(name, cohort, mode)
                check([int(r["seed"]) for r in data] == test["seeds"], f"{name} {mode}")
                for r in data:
                    check(
                        r["sha256"] == sha
                        and r["success"] == str(int(not r["all_failures"])),
                        r["seed"],
                    )
                    if name == "paced":
                        strict = (
                            r["success"] == "1"
                            and r["sequence"] == "1-3-6-4-1-3-6-4-1-3"
                            and r["end_3"] == "1"
                            and r["ordered_holds"] == "9"
                        )
                        check(int(r["strict"]) == int(strict), r["seed"])
                if mode == "standard":
                    rate(f"Dice {cohort} set / {name}", data, "success")
                    if name == "paced":
                        rate("Paced / all nine holds", data, "strict")


def check_starts():
    """With NumPy installed, reconstruct release parameters from every seed."""
    import numpy as np

    from baoding.simulate import draw as balls
    from dice.simulate import draw as dice

    base = RESULTS / "baoding/source"
    for stage in ("train", "val", "test"):
        for r in rows(base / (stage + ".csv")):
            mid, yaw, spacing = balls(int(r["seed"]))
            check(
                (*mid, yaw, spacing)
                == tuple(
                    float(r[k])
                    for k in ["dx_mm", "dy_mm", "dz_mm", "yaw_deg", "spacing_mm"]
                ),
                r["seed"],
            )
    seen = set()
    for cohort in ("lite", "paced"):
        base = RESULTS / "dice" / cohort
        ids = [int(x) for x in (base / "train.txt").read_text().splitlines()]
        ids += (
            load(base / "validation.json")["seeds"] + load(base / "test.json")["seeds"]
        )

        def point(seed, wide=False):
            d = dice(seed, wide)
            return (*(d.pos * 1000), np.rad2deg(d.yaw))

        unique(seen, [point(s) for s in ids], len(ids), cohort)
        for r in rows(base / "trials.csv"):
            expected = point(int(r["seed"]), r["mode"] == "stress")
            actual = [float(r[k]) for k in ("x_mm", "y_mm", "z_mm", "yaw_deg")]
            check(
                all(
                    math.isclose(x, y, abs_tol=1e-10, rel_tol=0)
                    for x, y in zip(actual, expected)
                ),
                r["seed"],
            )
    print("Reconstructed release parameters match the trial records.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--starts",
        action="store_true",
        help="rebuild release parameters with the simulation dependencies",
    )
    args = parser.parse_args()
    manifest = load(RESULTS / "manifest.json")
    for required in (
        "run.py",
        "baoding/clock.py",
        "baoding/pinky.py",
        "dice/lite.py",
        "dice/paced.py",
        "results/baoding/trials.csv",
        "results/dice/lite/trials.csv",
        "results/dice/paced/trials.csv",
    ):
        check(required in manifest, f"Missing manifest entry: {required}")
    for path, h in manifest.items():
        check(digest(ROOT / path) == h, f"SHA-256 mismatch: {path}")
    for name, size in SIZES.items():
        folder = "baoding" if name in ("clock", "pinky") else "dice"
        check((ROOT / folder / f"{name}.py").stat().st_size == size, name)
    check_balls()
    check_dice()
    if args.starts:
        check_starts()
    print("File, split and trial checks passed.")


if __name__ == "__main__":
    try:
        main()
    except (OSError, KeyError, ValueError) as exc:
        sys.exit(f"Verification failed: {exc}")
