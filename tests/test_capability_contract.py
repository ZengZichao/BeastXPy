"""Capability-manifest contracts: one manifest, one evidence vocabulary.

* the prior-family count stated in the manifest and in both documentation
  languages must equal the registry's emittable families;
* coverage rows must describe ``java-core`` as "official parsers + project
  TreeLikelihood shim, legacy Java initial posterior" - never as
  construct-only or as having no likelihood evaluation;
* reader-facing documents must not reintroduce the retired evidence phrasings.
"""

from __future__ import annotations

import re
from pathlib import Path

import pytest

from beastxpy import _contracts as C
from beastxpy.capabilities import load_capabilities
from beastxpy.registry import DISTRIBUTION_PARAMETERS

PROJECT_ROOT = Path(__file__).resolve().parents[1]

#: Wording that was removed when the Gate 3 semantics were corrected.  Any of
#: these reappearing in a user-visible string is a regression.
RETIRED_PHASINGS = (
    "construct-only",
    "no likelihood evaluation",
    "likelihood NOT evaluated",
    "full official validation",
    "the only mode that may be called official",
)


@pytest.fixture(scope="module")
def manifest() -> dict:
    return load_capabilities()


def _reason_cells(manifest: dict):
    for feature in manifest["features"]:
        for version in manifest["beast_versions"]:
            yield feature["id"], version, feature["versions"][version]["reason"]


def test_manifest_is_the_shared_schema(manifest):
    assert manifest["schema_version"] == C.SCHEMA_CAPABILITIES


def test_no_retired_evidence_phrasing(manifest):
    offenders = [
        (feature, version, phrasing)
        for feature, version, reason in _reason_cells(manifest)
        for phrasing in RETIRED_PHASINGS
        if phrasing in reason
    ]
    assert not offenders, offenders


def test_every_java_core_claim_names_what_was_evaluated(manifest):
    """A java-core reason must say it evaluates a legacy initial posterior."""
    incomplete = []
    for feature, version, reason in _reason_cells(manifest):
        if "java-core mode" not in reason:
            continue
        if "initial posterior" not in reason:
            incomplete.append((feature, version, reason))
    assert not incomplete, incomplete


def test_beagle_is_described_as_full_parser_plus_native_likelihood(manifest):
    for feature, version, reason in _reason_cells(manifest):
        if "--mode beagle" not in reason and "beagle`" not in reason:
            continue
        assert "native" in reason.lower(), (feature, version)


def test_emittable_vs_recognised_families_match_the_registry(manifest):
    """The prose count and the registry must be the same number."""
    block = manifest["features"][0]["versions"]["1.10.4"]
    assert block  # manifest is loaded; the count lives in its description

    manifest_text = (PROJECT_ROOT / "beastxpy" / "data" / "capabilities.yaml").read_text(
        encoding="utf-8"
    )
    match = re.search(r"Prior distributions \((\d+) emittable families", manifest_text)
    assert match, "the prior-family row no longer states a count"
    assert int(match.group(1)) == len(DISTRIBUTION_PARAMETERS)
    assert "13 emittable" not in manifest_text
    assert "13 families" not in manifest_text


def test_docs_state_the_same_prior_family_count():
    """Both doc languages must list exactly the registry's distribution names."""
    expected = set(DISTRIBUTION_PARAMETERS)
    for language in ("en", "zh"):
        text = (PROJECT_ROOT / "docs" / language / "configuration.md").read_text(encoding="utf-8")
        match = re.search(r"^\| (?:distributions|分布) \| (.+) \|$", text, flags=re.M)
        assert match, f"docs/{language}/configuration.md lost its distributions row"
        listed = {name.strip().strip("`") for name in re.split(r"[,、]", match.group(1))}
        assert listed == expected, (
            f"docs/{language}/configuration.md lists {sorted(listed)}; "
            f"the registry emits {sorted(expected)}"
        )


def test_expected_beagle_version_is_an_abi_series():
    """expected_version is an ABI series, not a point release."""
    from beastxpy.compare import EXPECTED_BEAGLE_VERSION

    assert EXPECTED_BEAGLE_VERSION == {"1.10.4": "3.1.x", "10.5.0": "4.0.x"}

    # The exact releases the submitted evidence ran belong to those series.
    observed = {"1.10.4": "3.1.2", "10.5.0": "4.0.1"}
    for beast, version in observed.items():
        series = EXPECTED_BEAGLE_VERSION[beast]
        major_minor = ".".join(series.split(".")[:2])
        assert version.startswith(major_minor + "."), (beast, series, version)

    english = (PROJECT_ROOT / "docs" / "en" / "reproducibility.md").read_text(encoding="utf-8")
    assert "ABI series" in english


def test_reader_facing_docs_never_call_java_core_construct_only():
    """A retired evidence phrasing in a reader-facing document is a regression."""
    files = [
        PROJECT_ROOT / "README.md",
        PROJECT_ROOT / "README.zh-CN.md",
        PROJECT_ROOT / "CONTRACT.md",
        PROJECT_ROOT / "CONTRACT.zh-CN.md",
    ]
    files += sorted((PROJECT_ROOT / "docs" / "en").glob("*.md"))
    files += sorted((PROJECT_ROOT / "docs" / "zh").glob("*.md"))
    offenders = []
    for path in files:
        text = path.read_text(encoding="utf-8")
        for phrase in ("construct-only", "仅构造", "no likelihood evaluation"):
            if phrase in text:
                offenders.append((str(path.relative_to(PROJECT_ROOT)), phrase))
    assert not offenders, offenders


def test_java_core_rows_state_what_is_evaluated():
    for name in ("README.md", "README.zh-CN.md", "CONTRACT.md", "CONTRACT.zh-CN.md"):
        text = (PROJECT_ROOT / name).read_text(encoding="utf-8")
        row = next(line for line in text.splitlines() if line.startswith("| `java-core`"))
        assert "initial posterior" in row or "初始后验" in row, (name, row)
        assert "shim" in row, (name, row)
