"""Reproduction-evidence contracts.

* ``lock`` never invents seed 1; it collects real seeds from a run workdir or
  records ``seed_scope: unverified``;
* the BEAGLE thread count is a tracked field and replay uses the lock value;
* ``--resume`` skips only when the XML/jar and the log artefacts still exist;
* the Nextflow template reads the tree logs the runner actually writes and
  keeps per-seed trace outputs unique;
* the LaTeX escaper is a single pass (no double escaping);
* the evidence script records the commands it actually ran.
"""

from __future__ import annotations

import importlib.util
import json
from pathlib import Path

import pytest

from beastxpy import lockfile as L
from beastxpy.config import ConfigParser
from beastxpy.reproducibility import (
    _latex_escape,
    content_fingerprint,
    generate_nextflow,
)
from beastxpy.runner import BeastRunner

CONFIG = "examples/config_subst_jc69.yaml"


def _seed_meta(directory: Path, seed: int, content: str, jar: str = "jarhash") -> None:
    seed_dir = directory / str(seed)
    seed_dir.mkdir(parents=True)
    (seed_dir / "run_meta.json").write_text(
        json.dumps(
            {
                "seed": seed,
                "status": "ok",
                "content_fingerprint": content,
                "jar_sha256": jar,
                "beast_version": "1.10.4",
            }
        ),
        encoding="utf-8",
    )


# ---------------------------------------------------------------------------
# Lock seeds
# ---------------------------------------------------------------------------


def test_lock_does_not_invent_seed_one():
    document = L.build_lock(CONFIG, beast_version="1.10.4")
    assert document["seeds"] == []
    assert document["seed_scope"] == "unverified"


def test_lock_collects_seeds_from_run_evidence(tmp_path):
    config = ConfigParser().parse(CONFIG)
    content = content_fingerprint(config)
    _seed_meta(tmp_path, 2, content)
    _seed_meta(tmp_path, 5, content)
    document = L.build_lock(CONFIG, beast_version="1.10.4", workdir=tmp_path)
    assert document["seeds"] == [2, 5]
    assert document["seed_scope"] == "run_evidence"


def test_lock_refuses_run_evidence_from_a_different_analysis(tmp_path):
    _seed_meta(tmp_path, 1, "BXP-deadbeefdeadbeef")
    with pytest.raises(L.LockError, match="fingerprint|configuration|different"):
        L.build_lock(CONFIG, beast_version="1.10.4", workdir=tmp_path)


def test_lock_without_seed_evidence_cannot_be_replayed(tmp_path):
    document = L.build_lock(CONFIG, beast_version="1.10.4")
    report = L.run_from_lock(
        document,
        config_path=CONFIG,
        workdir=tmp_path / "replay",
        force=True,
    )
    assert report.verdict != "run"
    assert "seed" in (report.reason or "").lower()


# ---------------------------------------------------------------------------
# BEAGLE threads
# ---------------------------------------------------------------------------


def test_beagle_threads_are_tracked_and_replayed_from_the_lock():
    assert "beagle.threads" in L.TRACKED_FIELDS
    document = L.build_lock(CONFIG, seeds=[1], beast_version="1.10.4", beagle_threads=4)
    assert document["beagle"]["threads"] == 4
    report = L.check_lock(document, config_path=CONFIG)
    mismatched = [item["field"] for item in report.mismatches]
    assert "beagle.threads" not in mismatched


# ---------------------------------------------------------------------------
# Resume
# ---------------------------------------------------------------------------


def _runner(tmp_path: Path) -> BeastRunner:
    return BeastRunner(CONFIG, str(tmp_path / "run"), seeds=[1])


def test_resume_skip_requires_the_trace_and_tree_files(tmp_path):
    runner = _runner(tmp_path)
    run_dir = tmp_path / "run" / "1"
    run_dir.mkdir(parents=True)
    previous = {
        "trace_log_path": str(run_dir / "seed_1_trace.log"),
        "tree_log_path": str(run_dir / "seed_1_tree.log"),
    }
    assert runner._skipped_result(1, run_dir, previous) is None

    (run_dir / "seed_1_trace.log").write_text("state\tposterior\n0\t-1\n", encoding="utf-8")
    (run_dir / "seed_1_tree.log").write_text("#NEXUS\n", encoding="utf-8")
    skipped = runner._skipped_result(1, run_dir, previous)
    assert skipped is not None and skipped.ok


def test_resume_meta_requires_matching_xml_and_jar(tmp_path):
    runner = _runner(tmp_path)
    previous = {
        "content_fingerprint": "BXP-aaaa",
        "xml_sha256": "xml-1",
        "jar_sha256": "jar-1",
    }
    assert runner._meta_matches(
        previous, "BXP-versioned", "BXP-aaaa", xml_sha256="xml-1", jar_sha256="jar-1"
    )
    assert not runner._meta_matches(
        previous, "BXP-versioned", "BXP-aaaa", xml_sha256="xml-2", jar_sha256="jar-1"
    )
    assert not runner._meta_matches(
        previous, "BXP-versioned", "BXP-aaaa", xml_sha256="xml-1", jar_sha256="jar-2"
    )


# ---------------------------------------------------------------------------
# Nextflow template
# ---------------------------------------------------------------------------


def test_nextflow_reads_the_tree_logs_the_runner_writes(tmp_path):
    config = ConfigParser().parse(CONFIG)
    text = generate_nextflow(config, str(tmp_path / "main.nf"))
    assert "trees/*.trees" not in text
    assert "trees/*_tree.log" in text
    assert 'path("trace.json")' not in text
    assert 'path("trace_${seed}.json")' in text


# ---------------------------------------------------------------------------
# LaTeX escaping
# ---------------------------------------------------------------------------


def test_latex_escape_is_single_pass():
    assert _latex_escape(r"a\b{c}_d") == r"a\textbackslash{}b\{c\}\_d"


# ---------------------------------------------------------------------------
# BEAGLE evidence command recording
# ---------------------------------------------------------------------------


def _evidence_module():
    path = Path(__file__).resolve().parent.parent / "tools" / "run_beagle_evidence.py"
    spec = importlib.util.spec_from_file_location("run_beagle_evidence", path)
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


def test_beagle_evidence_records_the_full_command(tmp_path):
    module = _evidence_module()
    command = module.evidence_command(
        "official_validate",
        out=tmp_path,
        versions=["1.10.4"],
        lib_dir=tmp_path / "lib",
        run=True,
        chain_length=1000,
    )
    joined = " ".join(command)
    assert "--out" in joined
    assert "--run" in joined
    assert "--chain-length 1000" in joined
    assert "--beagle-lib" in joined


# ---------------------------------------------------------------------------
# ABI-series compatibility for `beagle.expected_version`
# ---------------------------------------------------------------------------


def test_abi_series_matches_its_point_release():
    """A pre-series lock (4.0.1) must not mismatch a current series (4.0.x)."""
    assert L._values_match("beagle.expected_version", "4.0.1", "4.0.x")
    assert L._values_match("beagle.expected_version", "3.1.0", "3.1.x")
    assert L._values_match("beagle.expected_version", "3.1.x", "3.1.2")
    assert not L._values_match("beagle.expected_version", "3.1.0", "4.0.x")
    assert not L._values_match("java.version", "17.0.20", "17.0.21")


def test_check_lock_accepts_a_legacy_expected_version(monkeypatch):
    """A lock may record the legacy literal ``4.0.1`` rather than ``4.0.x``."""
    document = L.build_lock(CONFIG, seeds=[1], beast_version="10.5.0")
    document["beagle"]["expected_version"] = "4.0.1"
    if document.get("beagle", {}).get("expected_version") is None:
        document["beagle"]["expected_version"] = "4.0.1"

    # Make the current probe report the ABI label while everything else
    # matches the lock, so only the expected_version spelling could differ.
    real = L.current_environment

    def current_environment(**kwargs):
        facts = real(**kwargs)
        facts.setdefault("beagle", {})["expected_version"] = "4.0.x"
        return facts

    monkeypatch.setattr(L, "current_environment", current_environment)
    report = L.check_lock(document, config_path=CONFIG)
    mismatched = [item["field"] for item in report.mismatches]
    assert "beagle.expected_version" not in mismatched
