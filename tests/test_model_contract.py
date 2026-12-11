"""Assembly contracts: coverage extensions must pass the model invariants again.

``apply_coverage`` adds, removes and renames objects after the assembly checks;
the final document must still be closed (unique ids, backward references) and
the parameter invariants must still hold.  ``generate`` and ``run`` must also
assemble byte-identical documents from the same configuration.
"""

from __future__ import annotations

import pytest

from beastxpy.model import ModelAssembler, ModelAssemblyError


def _as_tree(children):
    return {"tag": "beast", "attrib": {}, "children": children}


def test_final_check_rejects_a_dangling_reference(config_basic):
    assembler = ModelAssembler(config_basic)
    bad = _as_tree([{"tag": "x", "attrib": {"idref": "missing"}, "children": []}])
    with pytest.raises(ModelAssemblyError, match="forward or dangling"):
        assembler._check_final_document(bad)


def test_final_check_rejects_a_duplicate_id(config_basic):
    assembler = ModelAssembler(config_basic)
    bad = _as_tree(
        [
            {"tag": "x", "attrib": {"id": "same"}, "children": []},
            {"tag": "y", "attrib": {"id": "same"}, "children": []},
        ]
    )
    with pytest.raises(ModelAssemblyError, match="duplicate id"):
        assembler._check_final_document(bad)


def test_final_check_rejects_a_forward_reference(config_basic):
    assembler = ModelAssembler(config_basic)
    bad = _as_tree(
        [
            {"tag": "x", "attrib": {"idref": "later"}, "children": []},
            {"tag": "y", "attrib": {"id": "later"}, "children": []},
        ]
    )
    with pytest.raises(ModelAssemblyError, match="forward or dangling"):
        assembler._check_final_document(bad)


@pytest.mark.parametrize(
    "fixture",
    [
        "config_empirical_tree.yaml",
        "config_discrete_trait.yaml",
        "config_starbeast.yaml",
        "config_mds.yaml",
    ],
)
def test_coverage_fixtures_still_assemble(config_parser, examples_dir, fixture):
    config = config_parser.parse(str(examples_dir / "coverage" / fixture))
    tree = ModelAssembler(config).assemble()
    assert tree["tag"] == "beast"


# ---------------------------------------------------------------------------
# `run` must not silently drop custom fragments
# ---------------------------------------------------------------------------


def _write_fragment_config(tmp_path, project_root, *, enabled):
    """Copy config_basic with an absolute alignment path and a fragment."""

    import yaml

    source = (project_root / "examples" / "config_basic.yaml").read_text(encoding="utf-8")
    raw = yaml.safe_load(source)
    raw["alignments"][0]["file"] = str(project_root / "examples" / "primates.fasta")
    raw["custom_fragments"] = {
        "enabled": enabled,
        "fragments": [
            {
                "name": "extra-parameter",
                "xml": '<parameter id="fragExtraParameter" value="1.0"/>',
                "anchor_id": "CrownCatarrhini",
                "position": "after",
            }
        ],
    }
    path = tmp_path / "config_fragments.yaml"
    path.write_text(yaml.safe_dump(raw, sort_keys=False), encoding="utf-8")
    return path


def test_run_assembly_splices_enabled_custom_fragments(tmp_path, project_root):
    from beastxpy.runner import BeastRunner

    config_path = _write_fragment_config(tmp_path, project_root, enabled=True)
    runner = BeastRunner(config_path=str(config_path), workdir=str(tmp_path / "runs"))
    runner._prepare_config()
    xml, _sidecars = runner._assemble()
    assert 'id="fragExtraParameter"' in xml
    assert runner.custom_fragments is not None
    assert runner.custom_fragments["custom_fragments"][0]["kind"] == "custom"


def test_run_assembly_accepts_the_cli_flag_for_a_disabled_block(tmp_path, project_root):
    from beastxpy.runner import BeastRunner

    config_path = _write_fragment_config(tmp_path, project_root, enabled=False)
    runner = BeastRunner(
        config_path=str(config_path),
        workdir=str(tmp_path / "runs"),
        allow_custom_fragments=True,
    )
    runner._prepare_config()
    xml, _sidecars = runner._assemble()
    assert 'id="fragExtraParameter"' in xml


def test_run_assembly_leaves_fragments_out_when_not_opted_in(tmp_path, project_root):
    from beastxpy.runner import BeastRunner

    config_path = _write_fragment_config(tmp_path, project_root, enabled=False)
    runner = BeastRunner(config_path=str(config_path), workdir=str(tmp_path / "runs"))
    runner._prepare_config()
    xml, _sidecars = runner._assemble()
    assert "fragExtraParameter" not in xml
    assert runner.custom_fragments is None


def test_generate_and_run_share_one_assembly_path(tmp_path):
    """The two entry points must emit the same document."""

    from beastxpy.api import BeastXPy
    from beastxpy.runner import BeastRunner

    generated = BeastXPy().generate_xml("examples/config_basic.yaml")
    runner = BeastRunner("examples/config_basic.yaml", workdir=str(tmp_path / "runs"))
    runner._prepare_config()
    assembled, _sidecars = runner._assemble()
    assert assembled == generated
