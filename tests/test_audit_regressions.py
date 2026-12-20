"""Regression tests for the 2026-12-15 audit findings (P1-1..P1-5, P2-1..P2-9).

Every test here fails on the audited revision (``abdb9d6``) and passes after
the fixes; none of them needs a JDK or a native BEAGLE library.
"""

from __future__ import annotations

import json
import os
import stat
import types
from pathlib import Path

import pytest

from beastxpy.assessment import assess_workdir, discover_chains, iter_chain_directories
from beastxpy.utils import parse_burnin_spec
from beastxpy.validator import XMLValidator
from beastxpy.xml_writer import atomic_write_text

REPO_ROOT = Path(__file__).resolve().parent.parent
EXAMPLES = REPO_ROOT / "examples"
REFERENCE_RESULTS = EXAMPLES / "empirical" / "results"


# ---------------------------------------------------------------------------
# P1-1: the shipped reference case must be consumable, and the report must not
# quote an assessment that describes a different set of chains.
# ---------------------------------------------------------------------------


def test_reference_case_layouts_yield_the_same_four_chains():
    direct = discover_chains(REFERENCE_RESULTS)
    nested = discover_chains(REFERENCE_RESULTS / "raw")
    assert [record["seed"] for record in direct] == [1, 2, 3, 4]
    assert [record["seed"] for record in nested] == [1, 2, 3, 4]
    assert all(record["trace_log"] and record["tree_log"] for record in direct)


def test_seed_directories_and_containers_are_both_understood(tmp_path):
    for name in ("1", "seed_2", "chain_3"):
        directory = tmp_path / "raw" / name
        directory.mkdir(parents=True)
        (directory / "trace.log").write_text("state\tposterior\n0\t1.0\n1\t1.0\n", encoding="utf-8")
    assert sorted(path.name for path in iter_chain_directories(tmp_path)) == [
        "1",
        "chain_3",
        "seed_2",
    ]
    records = assess_workdir(tmp_path, burnin=0.0)["chains"]
    assert [chain["seed"] for chain in records] == [1, 2, 3]


def test_report_does_not_quote_an_assessment_from_another_run(tmp_path):
    from beastxpy.report import collect_report_data

    assessment = json.loads((REFERENCE_RESULTS / "assessment.json").read_text(encoding="utf-8"))
    (tmp_path / "assessment.json").write_text(json.dumps(assessment), encoding="utf-8")

    data = collect_report_data(tmp_path, lang="en", with_plot=False)
    conclusion = data["conclusion"]
    assert conclusion["status"] == "no_chains"
    assert conclusion["assessed"] is False
    assert conclusion["assessment_out_of_scope"] is True
    assert data["assessment"]["available"] is False
    assert data["assessment"]["status"] == "out_of_scope"
    joined = " ".join(conclusion["reasons"])
    assert "does not describe this workdir" in joined


def test_report_quotes_an_assessment_that_matches(tmp_path):
    from beastxpy.report import collect_report_data

    # A workdir whose chains match the assessment's seeds: the verdict is used.
    for seed in (1, 2, 3, 4):
        chain_dir = tmp_path / "raw" / f"seed_{seed}"
        chain_dir.mkdir(parents=True)
        (chain_dir / f"seed_{seed}_trace.log").write_text(
            "state\tposterior\n0\t1.0\n1\t2.0\n", encoding="utf-8"
        )
    (tmp_path / "assessment.json").write_text(
        json.dumps(
            {
                "schema_version": "beastxpy.assessment/v1",
                "workdir": "somewhere/else",
                "verdict": "pass",
                "n_chains": 4,
                "chains": [{"seed": seed} for seed in (1, 2, 3, 4)],
            }
        ),
        encoding="utf-8",
    )
    data = collect_report_data(tmp_path, lang="en", with_plot=False)
    assert data["conclusion"]["assessed"] is True
    assert data["assessment"]["available"] is True


# ---------------------------------------------------------------------------
# P2-7: run.log is not a trace log
# ---------------------------------------------------------------------------


def test_run_log_only_directory_reports_a_missing_trace_not_a_parse_error(tmp_path):
    chain = tmp_path / "1"
    chain.mkdir()
    (chain / "run.log").write_text("BEAST stdout\n", encoding="utf-8")
    (chain / "run_meta.json").write_text(json.dumps({"seed": 1, "status": "ok"}), encoding="utf-8")

    doc = assess_workdir(tmp_path, burnin=0.0)
    entry = doc["chains"][0]
    assert entry["trace_log"] is None
    assert "no trace log found" in entry["incomplete_reason"]
    assert "could not be parsed" not in entry["incomplete_reason"]


# ---------------------------------------------------------------------------
# P1-2: attribute name/type/enumeration checks in the XML structure check
# ---------------------------------------------------------------------------


def _base_xml() -> str:
    from beastxpy.api import BeastXPy

    return BeastXPy().generate_xml(str(EXAMPLES / "config_subst_jc69.yaml"))


def _error_codes(xml_text: str, version: str = "1.10.4") -> set:
    findings = XMLValidator(version).validate_string(xml_text)
    return {finding.code for finding in findings if finding.severity == "error"}


def test_unknown_attribute_is_rejected():
    xml_text = _base_xml().replace("<treeLikelihood", '<treeLikelihood foo="bar"', 1)
    assert "UNKNOWN_ATTRIBUTE" in _error_codes(xml_text)


def test_non_integer_attribute_value_is_rejected():
    xml_text = _base_xml().replace('logEvery="', 'logEvery="abc', 1)
    # Undo the leftover numeric tail: logEvery="abc1000"
    assert "ATTRIBUTE_TYPE" in _error_codes(xml_text)


def test_enumeration_value_is_rejected():
    xml_text = _base_xml().replace('units="substitutions"', 'units="bogus"', 1)
    assert "ATTRIBUTE_ENUM" in _error_codes(xml_text)


def test_valid_documents_still_pass_the_structure_check():
    xml_text = _base_xml()
    assert not _error_codes(xml_text)
    assert not _error_codes(xml_text, "10.5.0")


def test_attribute_table_is_generated_and_in_sync_with_its_schema():
    spec = json.loads(
        (REPO_ROOT / "beastxpy" / "data" / "xml_attributes.json").read_text(encoding="utf-8")
    )
    assert spec["schema"] == "beastxpy-xml-attributes"
    assert set(spec["attributes"]) == {"1.10.4", "10.5.0"}
    # The three false negatives from the audit are covered by the table.
    assert spec["attributes"]["1.10.4"]["log"]["logEvery"]["type"] == "int"
    assert "substitutions" in spec["attributes"]["1.10.4"]["constantSize"]["units"]["values"]


# ---------------------------------------------------------------------------
# P2-1: written files follow the umask instead of always being 0600
# ---------------------------------------------------------------------------


@pytest.mark.skipif(
    os.name == "nt",
    reason=(
        "Windows has no POSIX permission bits: chmod() only toggles the read-only "
        "attribute and CPython reports st_mode 0o666 for any writable file "
        "(attributes_to_mode in Python/fileutils.c), so the umask cannot be "
        "observed through st_mode; test_atomic_write_output_is_readable_and_writable "
        "covers the portable half of this contract there"
    ),
)
@pytest.mark.parametrize(("mask", "expected"), [(0o022, 0o644), (0o077, 0o600)])
def test_atomic_write_mode_follows_umask(tmp_path, mask, expected):
    previous = os.umask(mask)
    try:
        target = atomic_write_text(str(tmp_path / "out.xml"), "<beast/>\n")
    finally:
        os.umask(previous)
    assert target.stat().st_mode & 0o777 == expected


def test_atomic_write_output_is_readable_and_writable(tmp_path):
    """The portable half of P2-1, for every platform including Windows.

    The umask handling exists so that a collaborator on a shared filesystem can
    open the artefact; asserting that directly keeps Windows covered, where the
    exact mode bits above are not observable.
    """
    previous = os.umask(0o077)
    try:
        target = atomic_write_text(str(tmp_path / "out.xml"), "<beast/>\n")
    finally:
        os.umask(previous)
    assert target.read_text(encoding="utf-8") == "<beast/>\n"
    mode = target.stat().st_mode
    assert mode & stat.S_IREAD
    assert mode & stat.S_IWRITE


# ---------------------------------------------------------------------------
# P2-8: pipeline --out writes a file when a file path is given
# ---------------------------------------------------------------------------


def test_pipeline_writes_a_single_file_for_a_file_path(tmp_path):
    from beastxpy.api import BeastXPy

    target = tmp_path / "pipe.smk"
    created = BeastXPy().generate_pipeline(
        str(EXAMPLES / "config_subst_jc69.yaml"), output_dir=str(target)
    )
    assert created == [str(target)]
    assert target.is_file()

    directory = tmp_path / "pipeline-dir"
    created = BeastXPy().generate_pipeline(
        str(EXAMPLES / "config_subst_jc69.yaml"), output_dir=str(directory)
    )
    assert directory.is_dir()
    assert created[0].endswith("Snakefile")


# ---------------------------------------------------------------------------
# P2-2: prefix abbreviations are gone, explicit aliases stay
# ---------------------------------------------------------------------------


def test_cli_abbreviations_are_disabled_but_aliases_work():
    from beastxpy.main import _parser

    parser = _parser()
    with pytest.raises(SystemExit):
        parser.parse_args(["quick", "--align", "x.fasta", "--out", "q.xml"])
    args = parser.parse_args(
        ["quick", "--alignment", "x.fasta", "--out", "q.xml", "--name", "quick"]
    )
    assert args.output == "q.xml"
    with pytest.raises(SystemExit):
        parser.parse_args(["run", "--config", "x.yaml", "--outdir2", "d"])


def test_report_and_assess_accept_a_workdir_option():
    from beastxpy.main import _parser

    parser = _parser()
    report = parser.parse_args(["report", "--workdir", "runs/1", "--output", "r.html"])
    assert report.workdir_option == "runs/1"
    assess = parser.parse_args(["assess", "--workdir", "runs/1"])
    assert assess.workdir_option == "runs/1"


# ---------------------------------------------------------------------------
# P1-4: run refuses to start without native BEAGLE, before writing anything
# ---------------------------------------------------------------------------


def _patch_environment(monkeypatch, runner_module):
    monkeypatch.setattr(
        runner_module, "probe_java", lambda: {"path": "/usr/bin/java", "version": "17"}
    )
    monkeypatch.setattr(
        runner_module,
        "resolve_jar_details",
        lambda version: {"path": "/tmp/beast.jar", "sha256": "0" * 64},
    )
    monkeypatch.setattr(runner_module, "lookup_beagle_details", lambda version: None)
    monkeypatch.setattr(runner_module, "_system_beagle_present", lambda: False)


def test_run_is_refused_without_native_beagle(monkeypatch, tmp_path):
    from beastxpy import runner as runner_module
    from beastxpy.runner import BeastRunner, RunEnvironmentError

    _patch_environment(monkeypatch, runner_module)
    workdir = tmp_path / "runs"
    runner = BeastRunner(
        config_path=str(EXAMPLES / "config_subst_jc69.yaml"),
        workdir=str(workdir),
        seeds=[1],
    )
    with pytest.raises(RunEnvironmentError) as excinfo:
        runner.run()
    assert "not started" in str(excinfo.value)
    assert getattr(excinfo.value, "fix", None)
    assert not workdir.exists()


def test_allow_no_beagle_escape_hatch_restores_the_old_behaviour(monkeypatch, tmp_path):
    from beastxpy import runner as runner_module
    from beastxpy.runner import BeastRunner

    _patch_environment(monkeypatch, runner_module)
    seen = {}

    def fake_run(cmd, **kwargs):
        seen["cmd"] = cmd
        return types.SimpleNamespace(returncode=1, stdout="", stderr="no beagle")

    monkeypatch.setattr(runner_module.subprocess, "run", fake_run)
    runner = BeastRunner(
        config_path=str(EXAMPLES / "config_subst_jc69.yaml"),
        workdir=str(tmp_path / "runs"),
        seeds=[1],
        allow_no_beagle=True,
    )
    summary = runner.run()
    assert summary.overall_ok is False
    assert (tmp_path / "runs" / "1").is_dir()


# ---------------------------------------------------------------------------
# P2-4: --beagle-threads reaches the BEAST command line, per version
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("version", "flag"), [("1.10.4", "-beagle_thread_count"), ("10.5.0", "-beagle_threads")]
)
def test_beagle_thread_count_is_forwarded(monkeypatch, tmp_path, version, flag):
    from beastxpy import runner as runner_module
    from beastxpy.runner import BeastRunner

    monkeypatch.setattr(
        runner_module, "probe_java", lambda: {"path": "/usr/bin/java", "version": "17"}
    )
    monkeypatch.setattr(
        runner_module,
        "resolve_jar_details",
        lambda requested: {"path": "/tmp/beast.jar", "sha256": "0" * 64},
    )
    monkeypatch.setattr(
        runner_module,
        "lookup_beagle_details",
        lambda requested: {"path": "/tmp/beagle", "version": requested},
    )
    calls = []

    def fake_run(cmd, **kwargs):
        calls.append(cmd)
        return types.SimpleNamespace(returncode=1, stdout="", stderr="")

    monkeypatch.setattr(runner_module.subprocess, "run", fake_run)
    runner = BeastRunner(
        config_path=str(EXAMPLES / "config_subst_jc69.yaml"),
        workdir=str(tmp_path / "runs"),
        seeds=[1],
        beast_version=version,
        beagle_threads=3,
    )
    runner.run()
    assert flag in calls[0]
    assert calls[0][calls[0].index(flag) + 1] == "3"
    meta = json.loads((tmp_path / "runs" / "1" / "run_meta.json").read_text(encoding="utf-8"))
    assert meta["beagle_threads"] == 3


# ---------------------------------------------------------------------------
# P1-5: one --burnin vocabulary for every command
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("raw", "expected"),
    [("auto", "auto"), ("0.1", 0.1), ("200", 200), ("0", 0)],
)
def test_parse_burnin_spec_matches_the_documented_rules(raw, expected):
    assert parse_burnin_spec(raw) == expected


@pytest.mark.parametrize("raw", ["1.5", "-1", "abc"])
def test_parse_burnin_spec_rejects_invalid_values(raw):
    with pytest.raises(ValueError):
        parse_burnin_spec(raw)


def test_trace_fraction_and_sample_count_agree():
    from beastxpy.tracestats import trace_command

    log = REPO_ROOT / "tests" / "golden" / "reference_diagnostics" / "tracer_input.log"
    by_fraction = trace_command(str(log), burnin=0.1)
    by_count = trace_command(str(log), burnin=200)
    assert by_fraction["burnin"] == by_count["burnin"] == 200
    assert by_fraction["burnin_fraction"] == 0.1


def test_assess_accepts_a_sample_count(tmp_path):
    chain = tmp_path / "1"
    chain.mkdir()
    rows = "\n".join(f"{index}\t{index * 0.5}" for index in range(100))
    (chain / "seed_1_trace.log").write_text(f"state\tposterior\n{rows}\n", encoding="utf-8")
    (chain / "run_meta.json").write_text(json.dumps({"seed": 1, "status": "ok"}), encoding="utf-8")
    doc = assess_workdir(tmp_path, burnin=20)
    assert doc["chains"][0]["burnin_mode"] == "samples"
    assert doc["chains"][0]["burnin_samples"] == 20


# ---------------------------------------------------------------------------
# P1-3: the meanInRealSpace hint states BEAST's real default
# ---------------------------------------------------------------------------


def test_mean_in_real_space_hint_does_not_claim_the_opposite_default():
    text = (REPO_ROOT / "beastxpy" / "diagnostics.py").read_text(encoding="utf-8")
    assert "default is the opposite" not in text
    assert "getAttribute(MEAN_IN_REAL_SPACE, false)" in text


# ---------------------------------------------------------------------------
# P2-6: the capability manifest states its scope
# ---------------------------------------------------------------------------


def test_capabilities_manifest_declares_its_scope():
    from beastxpy.capabilities import load_capabilities

    manifest = load_capabilities()
    scope = manifest.get("scope") or {}
    assert "shared by BEAST 1.10.4 and BEAST X 10.5.0" in " ".join(
        str(scope.get("summary", "")).split()
    )
    assert set(scope.get("x_only_features") or []) == {
        "age_statistic",
        "amino_acid_mixture",
        "tree_report",
    }


# ---------------------------------------------------------------------------
# P2-9: every subcommand is reachable and its help builds (no dead command,
# no crash in a lazily-formatted help string)
# ---------------------------------------------------------------------------


def test_every_subcommand_builds_its_help(capsys):
    from beastxpy.main import _parser

    parser = _parser()
    subparsers = next(action for action in parser._actions if action.dest == "command").choices
    assert len(subparsers) == 21
    for name in subparsers:
        with pytest.raises(SystemExit) as excinfo:
            parser.parse_args([name, "--help"])
        assert excinfo.value.code == 0
    captured = capsys.readouterr()
    assert "Gate" not in captured.out


# ---------------------------------------------------------------------------
# P2-9: in-process CLI dispatch (subprocess-based tests do not count towards
# coverage of beastxpy/main.py)
# ---------------------------------------------------------------------------


def _run_main(argv):
    from beastxpy.main import main

    try:
        return main(argv)
    except SystemExit as exc:  # argparse --help/version
        return int(exc.code or 0)


def test_cli_dispatch_covers_validate_generate_report_assess(tmp_path, capsys):
    good = tmp_path / "doc.xml"
    good.write_text(_base_xml(), encoding="utf-8")
    assert _run_main(["validate", "--xml", str(good)]) == 0

    bad = tmp_path / "bad.xml"
    bad.write_text(
        _base_xml().replace("<treeLikelihood", '<treeLikelihood foo="x"', 1), encoding="utf-8"
    )
    assert _run_main(["validate", "--xml", str(bad)]) == 1

    out = tmp_path / "gen.xml"
    assert (
        _run_main(
            [
                "generate",
                "--config",
                str(EXAMPLES / "config_subst_jc69.yaml"),
                "--output",
                str(out),
            ]
        )
        == 0
    )
    assert out.is_file()

    runs = tmp_path / "runs"
    report = tmp_path / "report.html"
    docs = tmp_path / "report.json"
    assert _run_main(["report", str(REFERENCE_RESULTS), "--output", str(report)]) == 0
    assert report.is_file()
    assert (
        _run_main(
            [
                "report",
                str(REFERENCE_RESULTS),
                "--output",
                str(report),
                "--json",
                str(docs),
            ]
        )
        == 0
    )
    assert docs.is_file()
    assert _run_main(["assess", str(REFERENCE_RESULTS)]) in (0, 1, 3)
    assert _run_main(["capabilities"]) == 0
    assert (
        _run_main(
            [
                "pipeline",
                "--config",
                str(EXAMPLES / "config_subst_jc69.yaml"),
                "--outdir",
                str(tmp_path / "pipe"),
            ]
        )
        == 0
    )
    assert (tmp_path / "pipe" / "Snakefile").is_file()
    assert runs.exists() is False
    capsys.readouterr()


# ---------------------------------------------------------------------------
# Second review of the same patch (2026-12-15, round 2): problems found while
# re-reading every hunk after the fixes had landed.
# ---------------------------------------------------------------------------


def test_beagle_threads_must_be_positive():
    # A count BEAST would reject is refused by the CLI (exit 2), not silently
    # clamped to 1.
    from beastxpy.main import _parser

    with pytest.raises(SystemExit) as excinfo:
        _parser().parse_args(["run", "--config", "c.yaml", "--beagle-threads", "0"])
    assert excinfo.value.code == 2


def test_burnin_help_does_not_advertise_auto_where_it_cannot_work(capsys):
    # tree-annotate and logcombine reject --burnin auto, so their help must not
    # offer it (the shared BURNIN_HELP text did).
    from beastxpy.main import _parser

    parser = _parser()
    for command in ("tree-annotate", "logcombine"):
        with pytest.raises(SystemExit):
            parser.parse_args([command, "--help"])
    text = capsys.readouterr().out
    assert "not available" in text
    assert "--burnin" in text


def test_pipeline_accepts_the_out_alias(tmp_path):
    # `--out` used to work only as an argparse prefix abbreviation of
    # --output-dir; allow_abbrev=False made that an error, so the alias is
    # explicit now.
    target = tmp_path / "pipe.smk"
    assert (
        _run_main(
            [
                "pipeline",
                "--config",
                str(EXAMPLES / "config_subst_jc69.yaml"),
                "--out",
                str(target),
            ]
        )
        == 0
    )
    assert target.is_file()


def test_report_labels_are_flat_strings():
    # The check names live in the same Dict[str, str] as every other label so
    # mypy can check them; a nested dict broke that.
    from beastxpy.report import LABELS_EN, LABELS_ZH

    for labels in (LABELS_EN, LABELS_ZH):
        assert all(isinstance(value, str) for value in labels.values())
        assert all(labels.get(f"check_name_{index}") for index in range(4))


def test_blocked_construct_wording_is_plain_language():
    # The finding is user-visible: no internal "Gate" jargon in the text.
    from beastxpy.fragments import _blocked_construct

    assert _blocked_construct("yangCodonModel", {}) == "codon GY94"
    assert "Gate" not in str(_blocked_construct("argTreeModel", {}))
    assert _blocked_construct("plainParameter", {}) is None


# ---------------------------------------------------------------------------
# Final landing check (2026-12-16): first-use behaviour of the CLI surface.
# ---------------------------------------------------------------------------


def test_missing_config_is_reported_without_python_boilerplate(capsys):
    from beastxpy.main import main

    assert main(["generate", "--config", "definitely-not-here.yaml"]) == 1
    err = capsys.readouterr().err + capsys.readouterr().out
    assert "FileNotFoundError" not in err
    assert "Configuration file not found" in err
    assert "next step:" in err


def test_validate_missing_xml_names_the_file_and_the_fix(capsys):
    from beastxpy.main import main

    assert main(["validate", "--xml", "definitely-not-here.xml"]) == 1
    out = capsys.readouterr()
    text = out.out + out.err
    assert "XML file not found: definitely-not-here.xml" in text
    assert "next step:" in text


def test_missing_partitions_are_reported_once(tmp_path):
    from beastxpy.config import ConfigParser

    fasta = tmp_path / "tiny.fasta"
    fasta.write_text(">a\nACGTACGTAC\n>b\nACGTACGTAC\n", encoding="utf-8")
    config = tmp_path / "nopart.yaml"
    config.write_text(
        "alignments:\n" "  - id: a1\n" f"    file: {fasta}\n" "    data_type: nucleotide\n",
        encoding="utf-8",
    )
    parser = ConfigParser()
    with pytest.raises(Exception) as excinfo:
        parser.parse(config)
    assert str(excinfo.value).count("at least one partition is required") == 1


def test_container_help_documents_the_real_exit_code():
    from beastxpy.main import _parser

    for action in _parser()._actions:
        if getattr(action, "dest", None) == "command":
            container = action.choices["container"]
            break
    else:  # pragma: no cover - parser layout changed
        pytest.fail("container subparser not found")
    assert "2 = missing --print" in (container.epilog or "")


def test_top_level_help_offers_a_starting_point():
    from beastxpy.main import _parser

    text = _parser().format_help()
    assert "start here:" in text
    assert "beastxpy quick --alignment" in text
    assert "beastxpy check-environment" in text


def test_python_dash_m_entry_point_works():
    import subprocess
    import sys

    env = dict(os.environ)
    env["PYTHONPATH"] = str(REPO_ROOT)
    result = subprocess.run(
        [sys.executable, "-m", "beastxpy", "--version"],
        capture_output=True,
        text=True,
        cwd=str(REPO_ROOT),
        env=env,
        timeout=120,
    )
    assert result.returncode == 0
    assert "beastxpy" in result.stdout
