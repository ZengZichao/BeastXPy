"""Fingerprint collision contracts: every scientific field moves the hash.

Changing a scientific value changes the fingerprint; changing a non-scientific
one (a warning, a log file name, prose) does not.  The sidecar records the
payload schema so an older fingerprint is never treated as equivalent.
"""

from __future__ import annotations

from beastxpy.reproducibility import analysis_fingerprint, content_fingerprint


def _fingerprints(config):
    return analysis_fingerprint(config), content_fingerprint(config)


def test_tip_date_value_changes_fingerprint(config_parser, examples_dir):
    config = config_parser.parse(str(examples_dir / "config_tip_dates.yaml"))
    base = _fingerprints(config)
    taxon = sorted(config.tip_dates)[0]
    before = config.tip_dates[taxon]["value"]
    config.tip_dates[taxon]["value"] = float(before) + 1.0
    assert _fingerprints(config) != base


def test_tip_date_direction_changes_fingerprint(config_parser, examples_dir):
    config = config_parser.parse(str(examples_dir / "config_tip_dates.yaml"))
    base = _fingerprints(config)
    taxon = sorted(config.tip_dates)[0]
    entry = config.tip_dates[taxon]
    entry["direction"] = "backwards" if entry["direction"] == "forwards" else "forwards"
    assert _fingerprints(config) != base


def test_tip_date_units_change_fingerprint(config_parser, examples_dir):
    config = config_parser.parse(str(examples_dir / "config_tip_dates.yaml"))
    base = _fingerprints(config)
    taxon = sorted(config.tip_dates)[0]
    config.tip_dates[taxon]["units"] = "months"
    assert _fingerprints(config) != base


def test_rlc_indicator_count_changes_fingerprint(config_parser, examples_dir):
    config = config_parser.parse(str(examples_dir / "config_rlc.yaml"))
    base = _fingerprints(config)
    config.partitions[0].clock_model.rlc_indicators += 1
    assert _fingerprints(config) != base


def test_analysis_block_changes_fingerprint(config_parser, examples_dir):
    config = config_parser.parse(str(examples_dir / "coverage" / "config_empirical_tree.yaml"))
    base = _fingerprints(config)
    config.analysis["weight"] = float(config.analysis.get("weight", 1.0)) + 1.0
    assert _fingerprints(config) != base


def test_custom_fragments_change_fingerprint(config_parser, examples_dir):
    config = config_parser.parse(str(examples_dir / "config_subst_jc69.yaml"))
    base = _fingerprints(config)
    config.custom_fragments = {
        "enabled": True,
        "fragments": [
            {
                "name": "root-height-stat",
                "xml": '<treeHeightStatistic id="rootHeight"><treeModel idref="treeModel"/></treeHeightStatistic>',
                "anchor_id": "speciation",
                "position": "before",
            }
        ],
    }
    assert _fingerprints(config) != base


def test_warnings_are_not_scientific(config_parser, examples_dir):
    config = config_parser.parse(str(examples_dir / "config_subst_jc69.yaml"))
    base = _fingerprints(config)
    config.warnings.append("a Gate-0 advisory that does not change the XML")
    assert _fingerprints(config) == base


# ---------------------------------------------------------------------------
# Schema version and migration
# ---------------------------------------------------------------------------


def test_sidecar_records_the_fingerprint_schema(tmp_path):
    """A sidecar must say which payload schema produced its hash."""
    import json

    from beastxpy.reproducibility import FINGERPRINT_SCHEMA_VERSION, write_fingerprint_json

    config = (
        __import__("beastxpy.config", fromlist=["ConfigParser"])
        .ConfigParser()
        .parse("examples/config_basic.yaml")
    )
    target = tmp_path / "demo.fingerprint.json"
    write_fingerprint_json(config, str(target))
    payload = json.loads(target.read_text(encoding="utf-8"))
    assert payload["fingerprint_schema"] == FINGERPRINT_SCHEMA_VERSION
    assert FINGERPRINT_SCHEMA_VERSION >= 2


def test_docs_explain_the_schema_migration():
    from pathlib import Path

    root = Path(__file__).resolve().parents[1]
    english = (root / "docs" / "en" / "reproducibility.md").read_text(encoding="utf-8")
    chinese = (root / "docs" / "zh" / "reproducibility.md").read_text(encoding="utf-8")
    assert "fingerprint_schema" in english and "fingerprint_schema" in chinese
    assert "mismatch" in english and "mismatch" in chinese
