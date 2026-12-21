# Validation evidence — 2026-12-21 (BeastXPy 0.1.3)

This directory is the replayable evidence package for the Gate 3 matrices,
the simulation studies and the reference case. Every number below was produced
with BeastXPy 0.1.3 by the commands shown; per-configuration stdout/stderr,
generated XML, jar and library hashes and exit codes are stored next to each
CSV. The earlier 0.1.2 evidence package is preserved in git tag `v0.1.2`.

## Environment

| Item | Value |
|---|---|
| Platform | Ubuntu 22.04.2 LTS, Linux 6.8.0-149-generic, x86_64 |
| Python | 3.11.0 (CPython) |
| JDK | Eclipse Adoptium OpenJDK 17.0.20.1 (`JAVA_HOME=[home]/开发依赖/jdk-17.0.20.1+1`; `java` SHA-256 `f5aed21d3a0b0f4b05d3a3f9fe71263916d5bc0d47b53aa52a3340b90f0b4805`) |
| BEAST 1.10.4 jar | `BEASTv1.10.4/lib/beast.jar`, SHA-256 `0f6eb4fdf7832c511aa8a1a99c233b88bec844698ae9322dabf8e74b156ae3b0` |
| BEAST X 10.5.0 jar | `BEASTv10.5.0/lib/beast.jar`, SHA-256 `df11dea1d7118ff1570ad687621912b776fb683c5023333f3dbf2bc762ee136d` |
| BEAGLE 3.1.2 | built from the pinned archive `dd872b484a3a9f0bce369465e60ccf4e4c0cd7bd5ce41499415366019f236275`; JNI `libhmsbeagle-jni.so` SHA-256 `7fcbc7d572bdcde0264b39a8bdb925d423edf7c33218b3bd3f8bb21f3757d249` |
| BEAGLE 4.0.1 | built from the pinned archive `9d258cd9bedd86d7c28b91587acd1132f4e01d4f095c657ad4dc93bd83d4f120`; JNI `libhmsbeagle-jni.so` SHA-256 `2adbad4ad7356c93529ce8fcb186ac538aa4fcf13e707578524eea272940e4df` |

The library build directories are not in the repository; rebuild them with
`tools/run_beagle_evidence.py` (it downloads the same archives, verifies the
SHA-256 and builds them) or with the commands recorded in its `evidence.json`.

## Gate 3 matrices

Commands (run from the repository root). The `java-core` rows exercise the
pure-Java tree-likelihood shim, so run them with no native BEAGLE library
exported (`BEASTX_BEAGLE_*` and BEAGLE entries in `LD_LIBRARY_PATH` unset);
with a native library visible, BEAST X 10.5.0's `BeagleTreeLikelihood` in the
`config_ancestral` and `config_discrete_trait` coverage fixtures tries to load
it and fails with `setCPUThreadCount not implemented in GeneralBeagleImpl`.
The `beagle` rows require the native library:

```
export JAVA_HOME=/path/to/jdk-17
python tools/official_validate.py --matrix "examples/config_*.yaml" \
  --mode java-core --versions 1.10.4 10.5.0 \
  --out validation_evidence/2026-12-21-java-core
python tools/validate_coverage.py --mode java-core --versions 1.10.4 10.5.0 \
  --out validation_evidence/2026-12-21-java-core-coverage

export BEASTX_BEAGLE_1_10_4_LIB=/path/to/beagle-3.1.2/lib
export BEASTX_BEAGLE_10_5_0_LIB=/path/to/beagle-4.0.1/lib
python tools/official_validate.py --matrix "examples/config_*.yaml" \
  --mode beagle --versions 1.10.4 --allow-packaged \
  --beagle-lib "$BEASTX_BEAGLE_1_10_4_LIB" \
  --out validation_evidence/2026-12-21-beagle-1.10.4
python tools/validate_coverage.py --mode beagle --versions 1.10.4 \
  --beagle-lib "$BEASTX_BEAGLE_1_10_4_LIB" \
  --out validation_evidence/2026-12-21-beagle-1.10.4-coverage

python tools/official_validate.py --matrix "examples/config_*.yaml" \
  --mode beagle --versions 10.5.0 --allow-packaged \
  --beagle-lib "$BEASTX_BEAGLE_10_5_0_LIB" \
  --out validation_evidence/2026-12-21-beagle-10.5.0
python tools/validate_coverage.py --mode beagle --versions 10.5.0 \
  --beagle-lib "$BEASTX_BEAGLE_10_5_0_LIB" \
  --out validation_evidence/2026-12-21-beagle-10.5.0-coverage
```

| Evidence directory | Mode | Result |
|---|---|---|
| `2026-12-21-java-core` | java-core | 32/32 examples executed-pass (16 configurations × 2 versions) |
| `2026-12-21-java-core-coverage` | java-core | 27/27 version-applicable coverage fixtures executed-pass (12 for 1.10.4, 15 for 10.5.0) |
| `2026-12-21-beagle-1.10.4` | beagle (BEAGLE 3.1.2) | 16/16 examples executed-pass |
| `2026-12-21-beagle-1.10.4-coverage` | beagle (BEAGLE 3.1.2) | 12/12 coverage fixtures executed-pass |
| `2026-12-21-beagle-10.5.0` | beagle (BEAGLE 4.0.1) | 16/16 examples executed-pass |
| `2026-12-21-beagle-10.5.0-coverage` | beagle (BEAGLE 4.0.1) | 15/15 coverage fixtures executed-pass |

Each Gate-3 directory contains `validation_matrix.csv` or
`coverage_matrix.csv`, `validation_details.json` (jar path, SHA-256, Java
version, BEAGLE version, the exact JVM command line, exit code and mode),
`logs/` with the full stdout/stderr per configuration and `xml/` with the
validated documents. `java-core` means the official parsers construct the
document and the project TreeLikelihood shim evaluates a legacy Java initial
posterior; it is not a claim about native BEAGLE likelihoods or model
adequacy. `beagle` means the full official parser set plus a native initial
likelihood/posterior check.

## Simulation studies

Logs under `2026-12-21-simulation-recovery/` are gzip-compressed (`.log.gz`,
`.trees.gz`) to keep the package small; gunzip before reading. The strict
study under `2026-12-21-simulation-strict/` is uncompressed.

- Strict end-to-end (`--study strict --sites 2000 --chain-length 500000
  --seeds 1,2`): both root-height 95% HPDs cover the true 0.10 (0.0853--0.1023
  and 0.0848--0.1025; medians 0.0949 and 0.0944). The `assess` verdict is
  `fail` because seed 2's `prior` ESS is 184.5 and `siteModel.alpha` ESS is
  199.2 (minimum per-chain ESS 226.5 and 184.5), below the 200 threshold.
- Parameter recovery (`--study recovery --seeds 1,2,3,4 --stdev-truth 0.3
  --stdev-truth 0.15 --replicates 2`): calibration coverage is 16/16 chains
  and `ucld.stdev` coverage is 6/8 (0.30) and 8/8 (0.15); minimum ESS is 9.2
  (0.30) and 51.5 (0.15); every cell-level `assess` verdict is `fail`.
  Complete per-replicate numbers are in `recovery_summary.json`.

## Reference case

`examples/empirical/results/` was regenerated with BeastXPy 0.1.3, BEAST X
10.5.0, native BEAGLE 4.0.1, JDK 17.0.20.1, Python 3.11.0 and seeds 1--4 on
Linux x86_64 (2026-12-21):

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
  --workdir validation_runs/primates_reference \
  --results examples/empirical/results \
  --beast-version 10.5.0 --seeds 1,2,3,4 --parallel 4 \
  --beagle-lib /path/to/beagle-4.0.1/lib
```

The four chains recorded 2,001 samples each; the 10% burn-in discarded 200,
retaining 1,801 per chain. Minimum per-chain ESS was 645.4, 611.2, 431.4 and
730.9; the largest classic split R-hat was 1.00192 and the largest
rank-normalised split R-hat 1.00196; ASDSF was 0.000130. The run took 81.4 s
of MCMC (four seeds in parallel) and 91.0 s in total on the machine above.
These are single-case timings and platform-specific floating-point/MCMC
trajectories, not a performance benchmark or a bit-reproducibility claim.

The historical 0.1.0 outputs are preserved in
`examples/empirical/results-0.1.0-historical/` for comparison; they are not the
current evidence.

## Path normalisation

Recorded commands, logs and manifests keep the paths they had at run time, with
one path-normalisation edit: absolute paths under the repository are relative
to the repository root, the parent workspace directory is `[workspace]`, and
external paths under the build user's data directory are `[home]`. No hash,
version, exit code or numeric result was changed.