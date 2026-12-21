# Validation

[English](validation.md) | [中文](../zh/validation.md)

BeastXPy runs four checks. Each answers a different question, and the difference matters when you read a result.

| Check | Question | Engine |
|---|---|---|
| Config check | Is the YAML a valid, self-consistent analysis? | pure Python |
| XML structure check | Is the generated XML structurally valid BEAST 1? | pure Python |
| Model check | Are the calibrations usable and non-contradictory? | pure Python |
| Java validation | Does the official BEAST jar accept and instantiate it? | Java |

(BEAST: Drummond & Rambaut 2007, Drummond et al. 2012 - see [references](references.md).)

## Step 1 — Read the check lines

`beastxpy generate --config demo.yaml --output demo.xml --beast-validate` prints one line per check on stderr. This is the real output for the [quickstart](quickstart.md) demo config:

```
Config check (parse-time, before generation): demo.yaml
Config check: OK
XML structure check: OK (0 warning(s), 0 error(s))
Model check: OK (4 finding(s))
  Model check [info] LOGNORMAL_LOG_SPACE_MEAN calibration root: calibration 'root' does not set meanInRealSpace in the YAML, so BeastXPy writes meanInRealSpace="false" and BEAST reads mean=3.4 and stdev=0.5 in log space. (BEAST 1.10.4's logNormalPrior parser defaults meanInRealSpace to false when the attribute is omitted - LogNormalDistributionModelParser reads getAttribute(MEAN_IN_REAL_SPACE, false) - so the generated document and a hand-written document without the attribute mean the same thing.) With offset 0 the actual prior median is 29.96 and the 95% interval is [11.25, 79.84]. Set parameters.meanInRealSpace: true if you intended mean to be the real-space mean (e.g. a date in Ma).
  Model check [info] AUTO_PRIOR clock.rate: automatic prior applied: clock.rate ~ oneOnXPrior (BeastXPy convention); override under parameter_priors
  Model check [info] AUTO_PRIOR frequencies: automatic prior applied: frequencies ~ uniformPrior(lower=0, upper=1) (BeastXPy convention); override under parameter_priors
  Model check [info] AUTO_PRIOR yule.birthRate: automatic prior applied: yule.birthRate ~ logNormalPrior(mean=2, stdev=1.5, offset=0.0, meanInRealSpace=false) (BEAUti-1.10.4 convention); override under parameter_priors
Java validation: BEAST 1.10.4: OK [mode=java-core (official parsers + project shim; legacy Java initial posterior evaluated; no native likelihood); tree_likelihood_rule_source=shim]
  WARNING: this was NOT a native-BEAGLE validation: mode=java-core (official parsers + project shim; legacy Java initial posterior evaluated; no native likelihood); tree_likelihood_rule_source=shim. Only the `beagle` mode uses the full official parser set with a native initial likelihood/posterior; install native BEAGLE and re-run for that stronger evidence.
```

How to read it:

* `Model check [info]` lines are informational, not faults: they restate what the log-space calibration mean actually means and name every automatic prior BeastXPy added (overridable under `parameter_priors`).
* The bracketed field on the `Java validation` line names the mode actually used. On a machine with native BEAGLE it reads `[mode=beagle ...]`, the WARNING line disappears, and the evidence is full official validation.

Exit code 0 means **every requested check actually ran and passed**. The distinct exit codes: 1 = config-check, XML-structure or model-check failure, or a bad config; 2 = Java validation could not run (no Java/jar); 3 = Java validation ran and BEAST rejected the document.

The XML structure check matches element names **case-sensitively**, because BEAST's parser registry is case-sensitive. A document containing `<TreeModel>` is rejected with `ELEMENT_CASE_MISMATCH` (the finding names the canonical `<treeModel>`), rather than silently accepted. It also checks attributes against a table built from the official parsers: an unknown attribute name, a value that is not an integer, a number or a boolean where BEAST expects one, and a value outside BEAST's own allowed list are all rejected - the same documents BEAST would refuse. `beastxpy/data/xml_attributes.json` holds that table for both BEAST versions, `tools/patch_xml_attributes.py` regenerates it from the packaged jars, and `python tools/patch_xml_attributes.py --check` fails if the committed table has drifted from them.

## Step 2 — Validate an existing XML

```
beastxpy validate --xml demo.xml --beast --beast-version 1.10.4
```

Here the labels differ slightly: `XML structure check` is the pure-Python structural validation, `Java validation` the BEAST validation. Exit codes: 0 ok; 1 structural errors; 2 BEAST validation could not run; 3 BEAST rejected it.

## Step 3 — Reproduce the repository matrices

```
python tools/official_validate.py --matrix "examples/config_*.yaml" --mode java-core
python tools/validate_coverage.py
```

The three steps above are the everyday surface. The rest of this page explains what the Java validation evidence does and does not prove.

## What Java validation actually runs

`--beast-validate` invokes the BEAST jar with an XML parse, MCMC object construction and a finite initial posterior evaluation. A `passed` status means the official parser accepted the document and the model graph could be built.

The low-level result has four states, never two: `executed-pass`, `executed-fail` (BEAST ran and rejected it), `not-run` (validation never started: timeout, missing XML, missing validator class) and `environment-missing` (no usable Java or jar). Every state carries a reason. The public CLI/API facade collapses `environment-missing` into `not-run` and keeps the distinction in `raw_status` and `environment_error` in the JSON, so the four-state detail is never lost. A check that did not run is never rendered as `OK`.

## Validation modes

Java validation runs in the strongest mode the machine supports:

| Mode | What it does | Parser used for the likelihood |
|---|---|---|
| `parse` | XML parse check only | official set + project `treeLikelihood` shim (see below) |
| `instantiate` | model construction check: parse + build the MCMC object graph **and read the initial posterior score**; native BEAGLE is not required, so the likelihood core is whichever the jar selects | official |
| `java-core` | Java core check: parse + instantiate + initial posterior through the project shim | official set + project `treeLikelihood` shim (see below) |
| `beagle` | likelihood library check: parse + instantiate + real native likelihood | official |

**The `parse` and `java-core` modes substitute a BeastXPy-supplied parser for the `<treeLikelihood>` subtree only.** BEAST's bundled pure-Java BEAGLE never implements the site log-likelihood entry point, so the legacy Java likelihood core is used instead. That parser is a validation harness component, not BEAST functionality and not a supported analysis path. Its syntax rules are a line-for-line mirror of `dr.evomodelxml.treelikelihood.BeagleTreeLikelihoodParser.rules` from both bundled BEAST versions, and a reflection test (`tests/test_beast_validation.py::test_shim_syntax_rules_equal_official_parser`) fails if they diverge. Java validation also records `tree_likelihood_rule_source=shim` or `official` in the environment stage and in the JSON result. A `<branchModel>` child is accepted by the mirrored rules but the shim cannot evaluate it; in that case it emits a `SHIM_BRANCH_MODEL` warning and uses only `<siteModel>`. `instantiate` and `beagle` run the stock official parser set; only `beagle` additionally requires a native hmsbeagle library, which is why native BEAGLE validation is the stronger evidence. The selection is automatic per BEAST version: `beagle` when a native hmsbeagle library is discoverable (`BEASTX_BEAGLE_<version>_LIB`, `BEASTX_BEAGLE_LIB`, `BEAGLE_HOME` or `BEAGLE_LIB`, each also tried with `/lib` and `/bin` appended, or a `beagle` directory next to the selected jar), otherwise `java-core`. A library that exists but fails to load is reported and the weaker core is used — an unusable BEAGLE is an environment fault, not a defect in the generated XML.

### Evidence strength (what a claim means)

| Mode | Parser set | Likelihood | Claim the evidence supports |
|---|---|---|---|
| `parse` | official parsers; project shim for the `treeLikelihood` subtree | none | the XML is well formed, its elements/ids are accepted at parse time, and the `treeLikelihood` subtree satisfies the shim's mirrored rule surface |
| `instantiate` | full official parser set | the core BEAST selects: native BEAGLE when the JVM can load it, otherwise the bundled Java core, which cannot evaluate a `treeLikelihood` | the official parsers build the MCMC object graph and the initial posterior score is finite; no native library is required, so a pass on a machine without it is a weaker statement than a `beagle` pass |
| `java-core` | official parsers + project `TreeLikelihood` shim | legacy Java initial posterior (project shim) | the model graph builds and the shim evaluates an initial Java posterior; the official `treeLikelihood` parser, native BEAGLE likelihood and `branchModel` semantics are not covered |
| `beagle` | full official parser set | real native hmsbeagle likelihood | full official validation under a real likelihood |

Every "supported" row in `beastxpy capabilities`, every reason string and every README statement refers to `java-core` unless it explicitly says `beagle`. When a release note, report or web page claims "validated against BEAST X.Y", state the mode and report the matrix actually run: platform × BEAST version × number of example configurations. The command below runs that matrix; it is not a claim until the output for your platform is recorded.

```
python tools/official_validate.py --matrix "examples/config_*.yaml" \
    --mode beagle --versions 1.10.4 10.5.0
```

`beastxpy capabilities` prints the source-jar SHA-256 recorded in `beastxpy/data/xml_spec.json` for each BEAST version, so a stale element whitelist is visible next to the installed BEAST version.

### Recorded evidence

The following matrix was run from this checkout on 2026-10-22 (Linux x86_64, Temurin JDK 17.0.20.1, bundled official jars; native BEAGLE built from the pinned source archives for each BEAST version). Each row is the complete `examples/config_*.yaml` set:

| BEAST version | Mode | Native BEAGLE | Examples passed |
|---|---|---|---|
| 1.10.4 | `beagle` | 3.1.2 (built from source, SHA-256 `dd872b48...`) | 16/16 |
| 10.5.0 | `beagle` | 4.0.1 (built from source, SHA-256 `9d258cd9...`) | 16/16 |

The matrices were rerun on 2026-12-21 with BeastXPy v0.1.3, Linux x86_64, Python 3.11.0, JDK 17.0.20.1 and BEAGLE 3.1.2 / 4.0.1 built from the same pinned archives. The complete evidence package (per-configuration stdout/stderr, generated XML, jar and library SHA-256, exact JVM commands, exit codes and CSVs) is shipped under `validation_evidence/`: java-core 32/32 examples, native-beagle 16/16 for each BEAST version, and 12/12 (1.10.4) plus 15/15 (10.5.0) coverage fixtures. Both beagle rows are full-parser, real-likelihood validation. The same checkout also passed every version-applicable coverage fixture in `examples/coverage/` (12/12 for BEAST 1.10.4 and 15/15 for BEAST X 10.5.0; three fixtures apply only to 10.5.0). The `beagle` rows are replayable: `tools/run_beagle_evidence.py` downloads the pinned BEAGLE archive, verifies its SHA-256, builds it (BEAGLE 4.0.1 with CMake, BEAGLE 3.1.2 with autotools), runs the matrix and writes `evidence.json` with commands, hashes and pass counts. The CI job `beagle-evidence` runs that script once per BEAST version on every push and uploads both artifacts. Building automatically requires a JDK; on a non-ASCII checkout path, build BEAGLE 3.1.2 from an ASCII directory (its autotools `javac` probe runs under `LC_ALL=C`).

A `java-core`-only run remains the fallback when native BEAGLE is unavailable. It instantiates the official object graph and evaluates a legacy pure-Java initial posterior through the project shim; as the *Evidence strength* table shows, it is weaker evidence than a `beagle` row and does not cover the official `treeLikelihood` parser or `branchModel` semantics.

### BEAUti-convention reference comparison

Golden files lock this generator's behaviour; they are not external truth. `tests/golden/beauti_reference/` adds hand-transcribed reference subsets for three representative analyses (JC69/strict/Yule, HKY+Gamma+UCLN with a calibration, and two GTR partitions). Their values come from the BEAUti 1.10.4 option classes that write the XML templates, corroborated by the BEAUti-generated `examples/Benchmarks/benchmark1.xml` in the BEAST source tree. `tests/test_beauti_reference.py` compares elements and attributes and asserts every deliberate difference explicitly: clock-rate prior family, gamma-shape prior family, GTR rate prior family, base-frequency prior family, and the calibration `meanInRealSpace` default. The references are not live BEAUti output (BEAUti is a GUI with no headless export in this environment), so this is structural equivalence evidence, not a posterior comparison.

### Reference-data case study (workflow demonstration)

`examples/empirical/` runs the complete workflow on the shipped `examples/primates.fasta` alignment (12 taxa, 898 aligned sites), which is BEAST's bundled `Primates_two_partition.nex` converted to FASTA with character-identical sequences (gaps included). The two calibrations (Catarrhini 25-30 Ma, Homininae 6-8 Ma) are demonstration bounds, not a reviewed fossil constraint set. This is not a new empirical study and not a biological conclusion; it shows that the pipeline can produce a reproducible result whose configured diagnostic thresholds were not crossed on reference data. The config has two partitions (HKY+G each), a strict clock, a Yule tree prior and two demonstration calibrations. Four seeds, 2,000,000 steps, logging every 1,000:

```
export JAVA_HOME=/path/to/jdk-17
export BEASTX_BEAGLE_10_5_0_LIB=/path/to/beagle-4.0.1/lib
python tools/run_reference_case.py \
    --workdir validation_runs/primates_reference \
    --results examples/empirical/results \
    --beast-version 10.5.0 --seeds 1,2,3,4 --parallel 4
```

The current run (BeastXPy v0.1.3, BEAST X 10.5.0, BEAGLE 4.0.1, JDK 17.0.20.1, Python 3.11.0, Linux x86_64, 2026-12-21; seeds 1--4 recorded in the lock from the run metadata, raw logs under `examples/empirical/results/raw/`):

| Metric | Result |
|---|---|
| `assess` verdict | `pass` (ESS 200, PSRF 1.01 thresholds) |
| chains / samples | 4 chains x 2,001 samples, 10% burn-in (1,801 retained) |
| minimum ESS per chain | 645.4 / 611.2 / 431.4 / 730.9 |
| max classic split R-hat | 1.00192 (all parameters); 1.00033 on the posterior |
| max rank-normalized split R-hat | 1.00196 (all parameters); 1.00036 on the posterior |
| ASDSF | 0.000130 |
| root height (seed 1) | median 49.90, 95% HPD [41.58, 58.95] |
| Catarrhini tmrca (seed 1) | median 26.10, 95% HPD [25.25, 27.80] |
| Homininae tmrca (seed 1) | median 7.56, 95% HPD [7.20, 8.07] |
| MCMC wall time | 81.38 s (four seeds in parallel) |
| total workflow time | 91.0 s |

The 0.1.0 historical table (minimum ESS 698.7, max rank R-hat 1.00266, lock seed 1 only) is preserved in `examples/empirical/results-0.1.0-historical/` and is not the current evidence. The earlier 0.1.2 evidence remains available at git tag `v0.1.2`.

The posterior summaries are in tree units as configured (calibration offsets are in Ma); they are a demonstration, not a dating result. The artefacts (config, generated XML, lock, assessment JSON, HTML/JSON report and the summary with commands/timings) are in `examples/empirical/results/`. A posterior comparison against a live BEAUti run is not claimed; the structural comparison is the BEAUti section above.

### Simulated end-to-end recovery

`tools/simulate_end_to_end.py` is the scientific companion to the parser matrix. It simulates a four-taxon JC69 alignment on a known rooted tree ((A:0.03,B:0.05):0.05,C:0.05,D:0.05; A sampled at age 0.02, so the root height is 0.10) with a strict clock fixed at rate 1.0, runs two independent seeds, and checks whether the 95% HPD of the root height contains 0.10.

```
python tools/simulate_end_to_end.py --out validation_runs/simulated_e2e \
    --beagle-lib /path/to/libhmsbeagle
```

The run recorded from this checkout (2,000 sites, 500,000 steps, BEAST X 10.5.0 with native BEAGLE 4.0.1, evidence in `validation_evidence/2026-12-21-simulation-strict/`) gave:

| seed | root-height 95% HPD | median | contains 0.10 |
|---|---|---|---|
| 1 | [0.0853, 0.1023] | 0.0949 | yes |
| 2 | [0.0848, 0.1025] | 0.0944 | yes |

The `assess` verdict for that short run was `fail` under the 200 ESS threshold: seed 2 had ESS 184.5 for `prior` and 199.2 for `siteModel.alpha` (minimum per-chain ESS 226.5 and 184.5). The script's own pass criterion is only HPD coverage of the known truth, not convergence. Inference uses JC69+Gamma(4) under a strict clock on data simulated under JC69 without gamma heterogeneity, so this study is a connectivity and bias probe under mild model misspecification, not a coverage study of the generating model.

### Parameter-recovery study (`--study recovery`)

The same script also runs an eight-taxon parameter-recovery study on data simulated under an uncorrelated lognormal clock. The tree is fixed with six true clades; branch rates are lognormal with the stated log standard deviation and are normalised to a time-weighted mean of 1. The root is calibrated with a normal(1.05, 0.15) prior while the true root age is 1.0. Each truth cell now uses **two independently simulated alignments** (simulation seeds differ per cell and are recorded in the summary), each with four MCMC seeds, 2,000 sites and 1,000,000 steps, so one cell is eight chains rather than eight views of one alignment:

```
python tools/simulate_end_to_end.py --study recovery \
    --out validation_runs/recovery --seeds 1,2,3,4 \
    --stdev-truth 0.3 --stdev-truth 0.15 \
    --beagle-lib /path/to/libhmsbeagle
```

The run recorded from this checkout (BEAST X 10.5.0, native BEAGLE 4.0.1, two replicates x four seeds per row, `validation_evidence/2026-12-21-simulation-recovery/`) gave:

| true ucld.stdev | root-age HPD covers 1.0 | ucld.stdev HPD covers truth | median relative error of ucld.stdev | minimum ESS (any chain) | minimum true-clade support |
|---|---|---|---|---|---|
| 0.30 | 8/8 | 6/8 (3/4 in each replicate) | 0.207 | 9.2 | 0.966 |
| 0.15 | 8/8 | 8/8 (4/4 in each replicate) | 0.295 | 51.5 | 0.996 |

These are complete, per-replicate results from `recovery_summary.json`, not a selected subset; ASDSF was not aggregated across replicates. Calibration coverage is 16/16 chains. Three of the six true clades (`A|B`, `C|D`, `G|H`) receive within-chain posterior support at or above 0.998 in every recorded chain; the minima for `E|F`, `A|B|C|D` and `E|F|G|H` are 0.982, 0.996 and 0.966, all in the 0.30 replicates, which is one reason a clade-support number is not a topology-recovery frequency (no alternative topology was compared, and the frequency across independent simulations was not estimated). Every replicate contains `ucld.stdev` ESS values below the 200 screening threshold (cell minima 9.2 and 51.5), and the 0.30 cell is upward-biased with one seed far above the truth (0.892), so all `assess` verdicts are `fail` and these rows remain a design demonstration rather than a recovery table. Longer chains, more replicates and a pre-specified diagnostic threshold are required before coverage or bias can be interpreted; the script reports ESS rather than hiding this limitation.

## `--allow-unvalidated`

It exists for debugging. Output produced under it is labelled `UNVALIDATED` and is never printed as `OK`. It does not apply to custom fragments: a spliced document must pass Java validation or generation is refused.
