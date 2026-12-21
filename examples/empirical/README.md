# BeastXPy reference-data case study

[English](README.md) | [中文](README.zh-CN.md)

This directory runs the complete BeastXPy workflow on the shipped
`examples/primates.fasta` alignment (12 taxa, 898 aligned sites). The sequences
are BEAST's bundled `examples/Data/Primates_two_partition.nex` (BEAST
1.10.4 / BEAST X 10.5.0 distributions, charsets 1-449 and 450-898) converted to
FASTA: all twelve sequences are character-identical, gaps included, and no new
empirical data were generated or downloaded.

The two calibrations (Catarrhini 25-30 Ma, Homininae 6-8 Ma) are demonstration
bounds chosen to exercise the calibration path; the config labels them
`fossil`/`literature` as provenance metadata, but they are **not** a reviewed
palaeontological constraint set. Do not reuse them as biological dating
constraints.

**Intended use.** A workflow and reproducibility demonstration. It is not a
biological inference about primate divergence times, and it is not a
publication-grade analysis. The alignment is a short tutorial alignment and
the chain length is chosen for a reproducible demonstration; the recorded
`assess` verdict is `pass`, but that only means the configured diagnostic
thresholds were not crossed.

## Files

| File | Content |
|---|---|
| `config_primates_reference.yaml` | two partitions (HKY+G each), strict clock, Yule tree prior, two demonstration calibrations |
| `results/config.yaml` | exact configuration used for the recorded run |
| `results/generated.xml` | BEAST XML produced by `generate --beast-validate` |
| `results/generated.fingerprint.json` | Gate-3 record for that document (`status=passed`, `mode=beagle`) |
| `results/generated_methods.tex` | LaTeX methods paragraph written with the validation result |
| `results/beastxpy.lock` | environment lock (jar, Java, BEAGLE, dependencies) |
| `results/assessment.json` | `assess` envelope (ESS, PSRF, ASDSF, verdict) |
| `results/report.html`, `results/report.json` | self-contained report and its machine-readable envelope |
| `results/case_study_summary.json` | commands, exit codes, timings and the assessment summary |
| `results/raw/seed_<n>/` | raw trace log, tree log, run.log and run_meta.json for every seed (current evidence) |
| `results-0.1.0-historical/` | the superseded 0.1.0 outputs, preserved for comparison |

**Path note.** `results/config.yaml` is a verbatim copy of
`examples/empirical/config_primates_reference.yaml` (the configuration used for
the recorded run). Alignment paths are resolved relative to the configuration
file, and its `file: ../primates.fasta` is written for the
`examples/empirical/` location. Invoke the canonical file in
`examples/empirical/` (as `tools/run_reference_case.py` does) rather than the
copy under `results/`: from there, `../primates.fasta` would resolve to a
missing `examples/empirical/primates.fasta`.

`results/` is produced by:

```
export JAVA_HOME=/path/to/jdk-17
export BEASTX_BEAGLE_1_10_4_LIB=/path/to/beagle-3.1.x/lib
python tools/run_reference_case.py \
    --workdir validation_runs/primates_reference \
    --results examples/empirical/results
```

The script refuses to invent diagnostics: if a statistic is not computable,
the assessment JSON records `not_computable` with a reason, and the summary
copies that value.

## Recorded result (2026-12-21)

BeastXPy v0.1.3, BEAST X 10.5.0, BEAGLE 4.0.1, JDK 17.0.20.1, Python 3.11.0, Linux x86_64; four seeds
in parallel, 2,000,000 steps, two partitions (HKY+G), strict clock, Yule prior
and two demonstration calibrations.

| Metric | Result |
|---|---|
| `assess` verdict | `pass` (ESS 200, PSRF 1.01 thresholds) |
| samples / burn-in | 2,001 recorded per chain; 200 discarded (10%); 1,801 retained |
| minimum ESS per chain | 645.4 / 611.2 / 431.4 / 730.9 |
| max classic split R-hat | 1.00192 (all parameters); 1.00033 on the posterior |
| max rank-normalized split R-hat | 1.00196 (all parameters); 1.00036 on the posterior |
| ASDSF | 0.000130 |
| root height (seed 1) | median 49.90, 95% HPD [41.58, 58.95] |
| Catarrhini tmrca (seed 1) | median 26.10, 95% HPD [25.25, 27.80] |
| Homininae tmrca (seed 1) | median 7.56, 95% HPD [7.20, 8.07] |
| MCMC wall time / total | 81.38 s / 91.0 s |

The numbers come from `results/assessment.json` and
`results/case_study_summary.json`; the four chains were run with seeds 1--4 and
the lock records that seed set from each seed's `run_meta.json`.

This is a reference-data workflow demonstration, not a biological dating
result.

## Posterior comparison with BEAUti

An independent BEAUti posterior comparison requires running BEAUti, which is a
GUI application; the validation environment for this repository has no
display and no BEAUti automation. What is checked instead is structural
equivalence of the XML conventions in
`tests/golden/beauti_reference/` and `tests/test_beauti_reference.py`
(element and attribute level, with every deliberate difference documented).
The posterior-summary comparison remains open and is listed in
`docs/en/limitations.md`; it is not claimed here.
