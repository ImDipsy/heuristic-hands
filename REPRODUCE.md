# Reproduce the results

Run commands from the project root. [Quick Start](README.md#quick-start) installs the two simulation dependencies. The reference platform was macOS arm64, Python 3.12.16, MuJoCo 3.15.0 and NumPy 2.2.6. Contact trajectories may diverge on other builds.

## 1. Check the records

```sh
python3 verify.py
python verify.py --starts
```

The first command uses only the Python standard library (3.9+). It checks [SHA-256 digests](results/manifest.json), exact controller sizes, seed coverage, split overlap and outcome counts. The second regenerates release parameters using NumPy and the task code. Neither command integrates physics.

| Experiment | Training starts | Validation | Held-out test | Published rows |
| --- | ---: | ---: | ---: | --- |
| Baoding Balls | 128 | 128 | 512 | [Clock and Pinky](results/baoding/trials.csv) |
| Dice Flip, original | 511 | 80 | 256 | [Lite](results/dice/lite/trials.csv) |
| Dice Flip, paced comparison | 564 | 80 | 256 | [Lite and Paced](results/dice/paced/trials.csv) |

**What is independent?** Within each task, the recorded training, validation and test starts are disjoint. The two dice experiments also use disjoint cohorts. The Baoding split excludes 1,434 earlier starts. Randomized test seeds were drawn after the controller files were frozen. Nominal demos are excluded. These checks cover the recorded splits and cannot establish independence from unrecorded work.

**What is paired?** Clock and Pinky each start from the same 512 placements with separately reset physics. In the second dice experiment, Lite and Paced share 256 starts. Stress doubles the perturbations from those same seeds. Static holds the first pose. Each condition has its own denominator. Failures stay in the records.

**What was selected?** Clock was the primary Baoding candidate. Pinky was a secondary comparison chosen for this release after evaluation. Lite's headline rate comes from its original test. Later results are a separate replication. The project page and demos use a subset of the evaluated controllers. Future tuning should use fresh test seeds.

## 2. Replay the benchmarks

```sh
python run.py clock --benchmark --jobs 4 --csv runs/clock.csv
python run.py pinky --benchmark --jobs 4 --csv runs/pinky.csv
python run.py lite --benchmark --jobs 4 --csv runs/lite.csv
python run.py lite --benchmark --paired --jobs 4 --csv runs/lite-paired.csv
python run.py paced --benchmark --jobs 4 --csv runs/paced.csv
```

Start with `--limit 4` for a short check. Each run reports how many pass/fail outcomes changed and lists their seeds. To examine one start, use `python run.py lite --seed 3109630861213`. CSV files are optional and never overwritten.

Add `--mode stress` or `--mode static` to any dice run. The paced comparison has two scores. The original task measures continuous rolling. The strict score additionally requires the prescribed sequence, all nine holds and a settled finish on 3.

## 3. Render the examples

```sh
python -m pip install -r requirements-render.txt
python render.py runs/demo.mp4
```

Rendering requires an OpenGL context. The [video](figures/demo.mp4) shows two pairs of six-second simulations at real-time speed. Pinky uses validation start 31 (seed 5927607605915811) to illustrate an early switch. Clock and both dice demos use the nominal start. The README loop shows both pairs in the same order as the video. Face history and turn totals are overlays computed after simulation.

## Provenance

On the reference platform, replaying the four released programs reproduced every recorded pass/fail outcome across 1,024 ball trials and 2,304 dice trials, including controls. These replays check implementation consistency. They add no new test starts.

The four Python policies are byte-for-byte copies of the frozen controllers. The count includes all pose values, timing, decoding and any trailing newline. The simulator, joint servos, sensor emulation, offline search, scoring and video code are separate.

- [Baoding source records](results/baoding/source/) retain the original split files and locks. Pinky corresponds to `pair.py` under the delayed, noisy `lag2` condition. Only the 60 s checkpoint is included here.
- [Lite](results/dice/lite/) and [Paced](results/dice/paced/) retain their original freeze, validation and test JSON. Training IDs were extracted from the search records. The original names were `wuji_lite.py` and `wuji_pace.py`.
- The historical manifests also list files from the research workspace. The release checks the selected policies and available inputs against those manifests. Its own manifest covers the reorganized evaluation code, assets, records and media. The package reproduces evaluation from frozen programs. It does not rerun the original search.

[Task diagram](figures/tasks.svg) · [Project overview](README.md)
