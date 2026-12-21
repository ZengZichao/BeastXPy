# Validation evidence — 2026-12-11 (BeastXPy 0.1.2)

This directory is the replayable evidence package for the Gate 3 matrices and
the reference case. The evidence was recorded with BeastXPy 0.1.2; the current
release is 0.1.3 (see `docs/en/validation.md`). Every number below was produced
on this machine by the commands shown; the per-configuration stdout/stderr, the
generated XML, the jar and library hashes and the exit codes are stored next to
each CSV.

## Environment

| Item | Value |
|---|---|
| Platform | macOS 27.2.1, arm64 |
| Python | 3.12.13 |
| JDK | Temurin/Homebrew OpenJDK 17.0.20 (`JAVA_HOME=[home]/opt/homebrew/opt/openjdk@17`) |
| BEAST 1.10.4 jar | `BEASTv1.10.4/lib/beast.jar`, SHA-256 `0f6eb4fdf7832c511aa8a1a99c233b88bec844698ae9322dabf8e74b156ae3b0` |
| BEAST X 10.5.0 jar | `BEASTv10.5.0/lib/beast.jar`, SHA-256 `df11dea1d7118ff1570ad687621912b776fb683c5023333f3dbf2bc762ee136d` |
| BEAGLE 3.1.2 | built from the pinned archive `dd872b484a3a9f0bce369465e60ccf4e4c0cd7bd5ce41499415366019f236275` (autotools, `--disable-sse` on arm64); JNI `libhmsbeagle-jni.jnilib` SHA-256 `728549942ea65f8ec98c6eca01cd31381d607c4bd6cb4d7411b8a205c583cda1` |
| BEAGLE 4.0.1 | built from the pinned archive `9d258cd9bedd86d7c28b91587acd1132f4e01d4f095c657ad4dc93bd83d4f120` (CMake); JNI `libhmsbeagle-jni.jnilib` SHA-256 `fb02931ee2420210ac399df4fe2ed5203d830a0fdf6eceab4e240bc9bb266f69` |

The library build directories are not in the repository; rebuild them with
`tools/run_beagle_evidence.py` (it downloads the same archives, verifies the
SHA-256 and builds them) or with the commands recorded in its `evidence.json`.

## Gate 3 matrices

Commands (run from the repository root):

```
export JAVA_HOME=/path/to/jdk-17
export BEASTX_BEAGLE_1_10_4_LIB=/path/to/beagle-3.1.2/lib
export BEASTX_BEAGLE_10_5_0_LIB=/path/to/beagle-4.0.1/lib

python tools/official_validate.py --matrix "examples/config_*.yaml" \
  --mode java-core --versions 1.10.4 10.5.0 \
  --out validation_evidence/2026-12-11-java-core
python tools/validate_coverage.py --mode java-core --versions 1.10.4 10.5.0 \
  --out validation_evidence/2026-12-11-java-core-coverage

python tools/official_validate.py --matrix "examples/config_*.yaml" \
  --mode beagle --versions 1.10.4 --allow-packaged \
  --out validation_evidence/2026-12-11-beagle-1.10.4
python tools/validate_coverage.py --mode beagle --versions 1.10.4 \
  --out validation_evidence/2026-12-11-beagle-1.10.4-coverage

python tools/official_validate.py --matrix "examples/config_*.yaml" \
  --mode beagle --versions 10.5.0 --allow-packaged \
  --out validation_evidence/2026-12-11-beagle-10.5.0
python tools/validate_coverage.py --mode beagle --versions 10.5.0 \
  --out validation_evidence/2026-12-11-beagle-10.5.0-coverage
```

| Evidence directory | Mode | Result |
|---|---|---|
| `2026-12-11-java-core` | java-core | 32/32 examples executed-pass (16 configurations × 2 versions) |
| `2026-12-11-java-core-coverage` | java-core | 27/27 version-applicable coverage fixtures executed-pass (12 for 1.10.4, 15 for 10.5.0) |
| `2026-12-11-beagle-1.10.4` | beagle (BEAGLE 3.1.2) | 16/16 examples executed-pass |
| `2026-12-11-beagle-1.10.4-coverage` | beagle (BEAGLE 3.1.2) | 12/12 coverage fixtures executed-pass |
| `2026-12-11-beagle-10.5.0` | beagle (BEAGLE 4.0.1) | 16/16 examples executed-pass |
| `2026-12-11-beagle-10.5.0-coverage` | beagle (BEAGLE 4.0.1) | 15/15 coverage fixtures executed-pass |

Simulation-recovery logs under `2026-12-11-simulation-recovery/` are gzip-compressed (`.log.gz`, `.trees.gz`) to keep the package small; gunzip before reading. Each Gate-3 directory contains `validation_matrix.csv` or `coverage_matrix.csv`,
`validation_details.json` (jar path, SHA-256, Java version, BEAGLE version,
the exact JVM command line, exit code and mode), `logs/` with the full
stdout/stderr per configuration and `xml/` with the validated documents.
`java-core` means the official parsers construct the document and the project
TreeLikelihood shim evaluates a legacy Java initial posterior; it is not a
claim about native BEAGLE likelihoods or model adequacy. `beagle` means the
full official parser set plus a native initial likelihood/posterior check.

## Reference case

`examples/empirical/results/` was regenerated with BeastXPy 0.1.2, BEAST X
10.5.0, native BEAGLE 4.0.1 and seeds 1--4:

- `beastxpy.lock` records seeds `[1, 2, 3, 4]` with `seed_scope:
  run_evidence`, the configuration hash, jar and BEAGLE library hashes and the
  26 tracked fields.
- `assessment.json` / `report.html` / `report.json` / `case_study_summary.json`
  are the diagnostics, the offline report and the step-by-step commands.
- `raw/seed_<n>/` holds the trace log, the tree log, `run.log` and
  `run_meta.json` for every seed; `raw/generated.xml` is the BEAST document.

Run it again with:

```
python tools/run_reference_case.py \
  --workdir validation_runs/primates_reference_012 \
  --beast-version 10.5.0 --seeds 1,2,3,4 --parallel 4
```

The four chains recorded 2,001 samples each; the 10% burn-in discarded 200,
retaining 1,801 per chain. The run took 70.3 s (four seeds in parallel) on the
machine above. These are single-case timings, not a performance benchmark.

The historical 0.1.0 outputs are preserved in
`examples/empirical/results-0.1.0-historical/` for comparison; they are not the
current evidence.

## Path normalisation

Recorded commands, logs and manifests keep the paths they had at run time, with
one path-normalisation edit: absolute paths under the build machine's home
directory are shown as `[workspace]` / `[home]`, and paths inside this
repository are relative to the repository root. No hash, version, exit code or
numeric result was changed.
