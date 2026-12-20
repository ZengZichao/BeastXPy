# BeastXPy

[![CI](https://github.com/ZengZichao/BeastXPy/actions/workflows/ci.yml/badge.svg)](https://github.com/ZengZichao/BeastXPy/actions/workflows/ci.yml)
[![PyPI](https://img.shields.io/pypi/v/beastxpy)](https://pypi.org/project/beastxpy/)
[![Python](https://img.shields.io/pypi/pyversions/beastxpy)](https://pypi.org/project/beastxpy/)
[![License](https://img.shields.io/badge/license-MIT_%2B_LGPL--2.1-blue)](./LICENSE)
[![ORCID](https://img.shields.io/badge/ORCID-0000--0001--6553--970X-a6ce39?logo=orcid&logoColor=white)](https://orcid.org/0000-0001-6553-970X)

BeastXPy generates, validates and diagnoses **BEAST 1** divergence-time analyses. It turns a strict YAML description into a BEAST XML document, checks that document against the packaged official BEAST 1.10.4 and BEAST X 10.5.0 jars (Java validation; the evidence each mode proves is described under [Verification](#verification)), runs the seed matrix, and reports what the MCMC output actually looks like.

Version 0.1.3. Python 3.10+.

## Install

```
python -m pip install beastxpy
beastxpy --version
```

Both BEAST jars ship inside the package, so Java validation works without a separate BEAST installation. A JDK is needed for validation and runs (`JAVA_HOME`); native BEAGLE is needed for a real likelihood (`BEASTX_BEAGLE_1_10_4_LIB`, `BEASTX_BEAGLE_10_5_0_LIB`). To work from a source checkout instead, run `python -m pip install .` there. Step-by-step setup: [docs/en/installation.md](docs/en/installation.md).

## The six-command workflow

```
beastxpy generate --config examples/config_subst_jc69.yaml --output out.xml --beast-validate
beastxpy check-data --config examples/config_subst_jc69.yaml
beastxpy run --config examples/config_subst_jc69.yaml --workdir runs/demo --seeds 1,2
beastxpy assess runs/demo --json runs/demo/assessment.json
beastxpy report runs/demo --output runs/demo/report.html --lang en
beastxpy lock --config examples/config_subst_jc69.yaml --workdir runs/demo --output beastxpy.lock
```

These six are the everyday workflow; `beastxpy --help` lists all 21 commands (`quick`, `validate`, `trace`, `tree-annotate`, `logcombine`, `compare`, `pipeline`, `reproduce`, ...). `beastxpy capabilities` prints the authoritative feature x version matrix and the scope it covers: the model subset shared by BEAST 1.10.4 and BEAST X 10.5.0, plus three BEAST X only features (age statistics, amino-acid mixtures, tree reports).

## What it does not do

BeastXPy does not assert convergence, does not select models, and does not judge whether a model suits your data. `assess` is diagnostics; `compare` computes marginal likelihoods and leaves the interpretation to you. See [docs/en/limitations.md](docs/en/limitations.md).

## Platform scope and related tools

BeastXPy targets the BEAST 1 lineage (1.10.4) and its maintained continuation BEAST X 10.5.0, not BEAST 2. BEAST 2 is a different program with a different XML schema and package ecosystem; existing BEAST 1 analyses and models (EBSP, StarBEAST1, random local clocks, empirical codon models, MDS) require that lineage. The novelty claimed here is the combination of four validation checks, packaged official jars, honest multi-chain diagnostics and lock-file reproducibility — not "YAML to XML" by itself. A comparison with BEAUti, babette (BEAST 2), BEASTifier, RevBayes and BEASTling is in [docs/en/index.md#positioning](docs/en/index.md#positioning); the Chinese overview is in [README.zh-CN.md](README.zh-CN.md) and [docs/zh/index.md](docs/zh/index.md).

## Documentation

English: [docs/en/index.md](docs/en/index.md) · [中文](README.zh-CN.md) · [docs/zh/index.md](docs/zh/index.md)

Installation, quick start, configuration, the full CLI reference, the four validation checks, native BEAGLE, pipelines, assessment, reporting, model comparison, reproducibility, custom XML fragments, containers, troubleshooting, the Python API, development notes, limitations and an FAQ.

## Verification

The repository carries three reproducible checks:

```
python -m pytest -q
python tools/official_validate.py --matrix "examples/config_*.yaml" --mode java-core
python tools/validate_coverage.py
```

Validation evidence is layered, and every claim in this README and in `beastxpy capabilities` uses `java-core` unless it names `beagle`:

| Mode | Parsers | Likelihood | What it proves |
|---|---|---|---|
| `parse` | official BEAST parsers plus BeastXPy's `TreeLikelihood` shim | none | the XML is well formed and the model graph can be built |
| `instantiate` | full official parser set | whatever core BEAST selects (native hmsbeagle when the JVM can load it) | the model graph builds and the initial posterior score is finite |
| `java-core` | official BEAST parsers plus BeastXPy's `TreeLikelihood` shim | legacy Java initial posterior through the shim | the model graph builds and the shim evaluates an initial Java posterior; the official `treeLikelihood` parser, native BEAGLE likelihood and `branchModel` semantics are not covered |
| `beagle` | full official parser set | real native hmsbeagle initial likelihood/posterior | full official parser set plus a *required* native likelihood |

Only `beagle` combines the full official parser set with a required native likelihood; cite `java-core` rows as object-graph plus legacy initial-posterior evidence, never as native-likelihood validation. Run the all-example matrix on each platform and BEAST version you intend to claim, and report the platform x BEAST version x example count from that run:

```
python tools/official_validate.py --matrix "examples/config_*.yaml" \
    --mode beagle --versions 1.10.4 10.5.0
```

See [docs/en/validation.md](docs/en/validation.md) for the mode details, including a recorded platform x version x example-count matrix (16/16 in `beagle` mode for both BEAST 1.10.4 with BEAGLE 3.1.2 and BEAST X 10.5.0 with BEAGLE 4.0.1 on the validation host).

`pytest -q` intentionally fails the Java-validation tests on a machine without a JDK (fail-not-skip is a locked policy). For the Java-free subset use:

```
python -m pytest -q -m "not java"
```

CI runs the full suite (with a JDK and BEAST) on 3 OSes x 3 Python versions (3.10, 3.11, 3.12) x 2 BEAST versions, plus a build-from-source `beagle` evidence job and byte-level drift guards for `xml_spec.json` and the `xml_attributes.json` attribute table. A separate workflow builds `deploy/Dockerfile` and smoke-tests the image whenever `deploy/` changes; it never pushes an image.

## Data availability

The alignments under `examples/` are short published/reference sequences used only to exercise the workflow; no new empirical data were generated for this repository. They are not intended for biological inference. Recorded validation results for the paper are in `docs/en/validation.md`. The end-to-end reference-data case study (config, generated XML, lock, assessment and report) is in `examples/empirical/`; it uses the same shipped tutorial alignment and is explicitly a workflow demonstration, not a biological result.

## Author

BeastXPy is developed and maintained by **ZengZichao (曾子超)** — zengzichao@sjtu.edu.cn · ORCID [0000-0001-6553-970X](https://orcid.org/0000-0001-6553-970X).

## Licence

MIT AND LGPL-2.1-only. BEAST itself is LGPL-2.1-only and the jars keep their own `META-INF/LICENSE.txt` and `META-INF/NOTICE.txt`. See `LICENSE` and `NOTICE`.
