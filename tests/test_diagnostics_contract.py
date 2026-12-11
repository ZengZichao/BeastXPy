"""Multichain-diagnostics honesty contracts.

* a parameter present in only some chains must not produce a multichain
  statistic (n_present / n_chains / missing_chains are reported instead);
* one or two finite samples must not be reported as ACT=1 / ESS=n;
* non-finite samples must disable ACT/ESS instead of silently compressing the
  series, and must surface as an assess finding (error for
  likelihood/posterior) in the JSON, the HTML report and the verdict;
* tree logs with different taxon sets must not produce an ASDSF number.
"""

from __future__ import annotations

import json
import math
from pathlib import Path

import numpy as np
import pytest

from beastxpy import assessment
from beastxpy.tracestats import (
    TraceError,
    compute_multichain_psrf,
    compute_multichain_rank_diagnostics,
    compute_trace_stats,
    split_frequencies_from_trees,
)
from beastxpy.treetools import NexusTree


def _column(stats, name):
    return next(c for c in stats["columns"] if c["name"] == name)


# ---------------------------------------------------------------------------
# Partial chains
# ---------------------------------------------------------------------------


def test_partial_chain_column_is_not_computable():
    chains = [
        {"x": np.arange(50.0)},
        {"x": np.arange(50.0, 100.0)},
        {"y": np.arange(50.0)},
    ]
    classic = compute_multichain_psrf(chains, split=True, threshold=1.1)
    entry = classic["values"]["x"]
    assert entry["psrf"] is None
    assert entry["n_present"] == 2
    assert entry["n_chains"] == 3
    assert entry["missing_chains"] == [2]
    assert "2 of 3" in entry["reason"]

    rank = compute_multichain_rank_diagnostics(chains)
    rentry = rank["values"]["x"]
    assert rentry["rank_psrf"] is None
    assert rentry["ess_bulk"] is None
    assert rentry["ess_tail"] is None
    assert rentry["n_present"] == 2
    assert rentry["missing_chains"] == [2]


# ---------------------------------------------------------------------------
# Short chains
# ---------------------------------------------------------------------------


def test_two_sample_trace_has_no_ess_or_act():
    stats = compute_trace_stats({"posterior": np.array([1.0, 2.0])})
    column = _column(stats, "posterior")
    assert math.isnan(column["act"])
    assert math.isnan(column["ess"])
    assert any("ACT/ESS" in w or "ESS/ACT" in w for w in stats["warnings"])


def test_short_chains_are_not_summed_into_a_fake_ess():
    values = np.array([1.0, 2.0, 10.0, 11.0])
    stats = compute_trace_stats({"posterior": values}, chains=[(0, 2), (2, 4)], burnin=0)
    column = _column(stats, "posterior")
    assert math.isnan(column["ess"])
    assert math.isnan(column["act"])
    assert all(math.isnan(c["act"]) for c in column["per_chain"])


# ---------------------------------------------------------------------------
# Non-finite samples
# ---------------------------------------------------------------------------


def test_nonfinite_samples_disable_act_and_ess():
    values = np.arange(200.0)
    values[100] = np.nan
    stats = compute_trace_stats({"posterior": values})
    column = _column(stats, "posterior")
    assert column["n_nonfinite"] == 1
    assert math.isnan(column["act"])
    assert math.isnan(column["ess"])
    assert any("non-finite" in w for w in stats["warnings"])


def test_nonfinite_multichain_input_is_not_computable():
    bad = np.arange(50.0)
    bad[10] = np.inf
    classic = compute_multichain_psrf([{"x": bad}, {"x": np.arange(50.0)}], split=True)
    assert classic["values"]["x"]["psrf"] is None
    rank = compute_multichain_rank_diagnostics([{"x": bad}, {"x": np.arange(50.0)}])
    assert rank["values"]["x"]["rank_psrf"] is None


def _make_seed_dir(workdir: Path, seed: int, trace_text: str) -> Path:
    seed_dir = workdir / str(seed)
    seed_dir.mkdir(parents=True)
    (seed_dir / f"seed_{seed}_trace.log").write_text(trace_text, encoding="utf-8")
    (seed_dir / "run.log").write_text("", encoding="utf-8")
    (seed_dir / "run_meta.json").write_text(
        json.dumps({"seed": seed, "status": "ok", "exit_code": 0}), encoding="utf-8"
    )
    return seed_dir


def test_nan_likelihood_surfaces_as_error_finding(tmp_path):
    rows = ["state\tposterior\tlikelihood"]
    for i in range(30):
        likelihood = "nan" if i == 20 else f"{-100.0 - i * 0.01:.4f}"
        rows.append(f"{i*100}\t{-50.0 - i * 0.01:.4f}\t{likelihood}")
    _make_seed_dir(tmp_path, 1, "\n".join(rows) + "\n")

    doc = assessment.assess_workdir(tmp_path, burnin=0.0, ess=1.0, psrf=1.01)

    likelihood = doc["chains"][0]["parameters"]["likelihood"]
    assert likelihood["n_nonfinite"] == 1
    codes = {reason["id"]: reason for reason in doc["reasons"]}
    assert "parameter-nonfinite" in codes
    assert codes["parameter-nonfinite"]["severity"] == "error"
    assert doc["verdict"] == "fail"


def test_nonfinite_finding_reaches_the_html_report(tmp_path):
    """The warning must survive into the offline report, not just the JSON."""
    rows = ["state\tposterior\tlikelihood"]
    for i in range(30):
        likelihood = "nan" if i == 20 else f"{-100.0 - i * 0.01:.4f}"
        rows.append(f"{i*100}\t{-50.0 - i * 0.01:.4f}\t{likelihood}")
    _make_seed_dir(tmp_path, 1, "\n".join(rows) + "\n")

    doc = assessment.assess_workdir(tmp_path, burnin=0.0, ess=1.0, psrf=1.01)
    html = assessment.render_html(doc)
    assert "parameter-nonfinite" in html
    assert "fail" in html.lower()


def test_nan_parameter_is_only_a_warning(tmp_path):
    rows = ["state\tposterior\tclock.rate"]
    for i in range(30):
        rate = "nan" if i == 20 else f"{0.01 + i * 0.0001:.6f}"
        rows.append(f"{i*100}\t{-50.0 - i * 0.01:.4f}\t{rate}")
    _make_seed_dir(tmp_path, 1, "\n".join(rows) + "\n")

    doc = assessment.assess_workdir(tmp_path, burnin=0.0, ess=1.0, psrf=1.01)

    codes = {reason["id"]: reason for reason in doc["reasons"]}
    assert "parameter-nonfinite" in codes
    assert codes["parameter-nonfinite"]["severity"] == "warning"
    assert doc["verdict"] == "warn"


# ---------------------------------------------------------------------------
# ACT truncation
# ---------------------------------------------------------------------------


def test_act_truncation_surfaces_as_warning(tmp_path, monkeypatch):
    rows = ["state\tposterior"]
    rows.extend(f"{i}\t{float(i % 7):.6f}" for i in range(60))
    _make_seed_dir(tmp_path, 1, "\n".join(rows) + "\n")

    real = assessment.compute_trace_stats

    def with_truncation(values, **kwargs):
        stats = real(values, **kwargs)
        for column in stats["columns"]:
            column["act_truncated"] = True
            for chain in column.get("per_chain", []):
                chain["act_truncated"] = True
        return stats

    monkeypatch.setattr(assessment, "compute_trace_stats", with_truncation)
    doc = assessment.assess_workdir(tmp_path, burnin=0.0, ess=1.0, psrf=1.01)

    assert doc["chains"][0]["parameters"]["posterior"]["act_truncated"] is True
    codes = {reason["id"] for reason in doc["reasons"]}
    assert "act-truncated" in codes


# ---------------------------------------------------------------------------
# ASDSF tip sets
# ---------------------------------------------------------------------------


def test_split_frequencies_reject_inconsistent_tip_sets():
    trees = [
        NexusTree(newick="(A:1.0,B:1.0);", translation={}, metadata={}),
        NexusTree(newick="(A:1.0,C:1.0);", translation={}, metadata={}),
    ]
    with pytest.raises(TraceError, match="taxon set|tip set"):
        split_frequencies_from_trees(trees)
