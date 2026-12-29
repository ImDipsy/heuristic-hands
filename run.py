"""Run a single release or replay a frozen benchmark in CPU MuJoCo."""

import argparse
import csv
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

from baoding.simulate import simulate as orbit
from dice.evaluate import simulate as tumble
from verify import SIZES, trials


def measure(job):
    name, seed, mode = job
    if name in ("clock", "pinky"):
        result, _ = orbit(name, seed)
    else:
        result, _ = tumble(name, seed, mode)
    return {"controller": name, "seed": seed, "mode": mode, **result}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("controller", choices=SIZES)
    group = parser.add_mutually_exclusive_group()
    group.add_argument(
        "--benchmark", action="store_true", help="replay the published test seeds"
    )
    group.add_argument("--seed", type=int, help="one release (default: nominal)")
    parser.add_argument(
        "--paired", action="store_true", help="run Lite on the Paced cohort"
    )
    parser.add_argument(
        "--mode",
        choices=["standard", "stress", "static"],
        default="standard",
        help="dice condition",
    )
    parser.add_argument("--jobs", type=int, default=1)
    parser.add_argument("--limit", type=int, help="replay just the first N test seeds")
    parser.add_argument(
        "--csv", type=Path, help="write per-trial results to a new file"
    )
    args = parser.parse_args()
    name = args.controller
    balls = name in ("clock", "pinky")
    if args.jobs < 1 or (args.seed or 0) < 0:
        parser.error("Use positive jobs and nonnegative seeds.")
    if args.limit is not None and (not args.benchmark or args.limit < 1):
        parser.error("--limit requires --benchmark and a positive count.")
    if args.paired and (name != "lite" or not args.benchmark):
        parser.error("--paired requires lite --benchmark.")
    if balls and args.mode != "standard":
        parser.error("Only dice has stress and static conditions.")
    if args.csv and args.csv.exists():
        parser.error("Output exists. Choose a new file.")

    expected = {}
    if args.benchmark:
        data = trials(name, "paced" if args.paired else None, args.mode)
        expected = {int(r["seed"]): r for r in data[: args.limit]}
        if not expected:
            parser.error("No matching test records.")
    jobs = [(name, s, args.mode) for s in (list(expected) or [args.seed or 0])]
    if args.jobs == 1 or len(jobs) == 1:
        results = list(map(measure, jobs))
    else:
        with ProcessPoolExecutor(max_workers=min(args.jobs, len(jobs))) as pool:
            results = list(pool.map(measure, jobs))
    if args.csv:
        args.csv.parent.mkdir(exist_ok=True, parents=True)
        with args.csv.open("x", newline="") as f:
            w = csv.DictWriter(f, fieldnames=results[0])
            w.writeheader()
            w.writerows(results)

    key = "passed" if balls else "success"
    if not args.benchmark:
        r = results[0]
        status = "PASS" if r[key] else "FAIL"
        detail = (
            f"{r['turns']:.3f} turns, {r['reads']} encoder samples"
            if balls
            else f"{r['net_turns']:.3f} turns, {r['changes']} changes, faces {r['sequence']}"
        )
        print(f"{name}  {status}  {detail}")
        if not r[key]:
            print(r["failed" if balls else "all_failures"])
        if name == "paced":
            print(
                f"Ordered holds: {r['ordered_holds']}/9, strict pass: {bool(r['strict'])}"
            )
        return

    for metric in [key, "strict"] if name == "paced" else [key]:
        k = sum(r[metric] for r in results)
        changed = [
            r["seed"] for r in results if int(expected[r["seed"]][metric]) != r[metric]
        ]
        print(
            f"{name} / {args.mode} / {metric}: {k}/{len(results)} ({k / len(results):.2%}), {len(changed)} outcomes differ"
        )
        if changed:
            print("Changed seeds:", *changed)


if __name__ == "__main__":
    main()
