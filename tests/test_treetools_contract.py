"""Pure-Python node-age contracts.

The fallback (a) accepts explicit per-tip heights, (b) labels ages computed
without them as relative to the youngest tip, and (c) refuses a declared
heterochronous tree when no tip heights are available instead of silently
assuming contemporaneous tips.
"""

from __future__ import annotations

import pytest

from beastxpy.treetools import (
    NexusTree,
    TreeToolsError,
    annotate_tree_command,
    clade_statistics,
)


def _nexus(trees) -> str:
    lines = ["#NEXUS", "Begin trees;"]
    for index, tree in enumerate(trees):
        lines.append(f"  Tree STATE_{index} = {tree};")
    lines.append("End;")
    return "\n".join(lines) + "\n"


def _tree(newick: str) -> NexusTree:
    return NexusTree(newick=newick, translation={}, metadata={})


def test_relative_ages_are_labelled_without_tip_heights():
    stats = clade_statistics([_tree("((A:1,B:2):1,C:3);")])
    assert stats["height_basis"] == "relative_to_youngest_tip"
    assert stats["absolute_ages"] is False
    assert stats["root"]["mean_height"] == pytest.approx(3.0)


def test_tip_heights_produce_absolute_ages():
    stats = clade_statistics(
        [_tree("((A:1,B:2):1,C:3);")], tip_heights={"A": 0.0, "B": 5.0, "C": 0.0}
    )
    assert stats["height_basis"] == "tip_heights"
    assert stats["absolute_ages"] is True
    # AB = max(0+1, 5+2) = 7; root = max(7+1, 0+3) = 8.
    assert stats["root"]["mean_height"] == pytest.approx(8.0)


def test_missing_tip_height_is_refused():
    with pytest.raises(TreeToolsError, match="tip"):
        clade_statistics([_tree("((A:1,B:2):1,C:3);")], tip_heights={"A": 0.0})


def test_python_fallback_refuses_heterochronous_without_tip_dates(tmp_path):
    trees = tmp_path / "trees.trees"
    trees.write_text(_nexus(["((A:1,B:2):1,C:3)"]), encoding="utf-8")
    with pytest.raises(TreeToolsError, match="heterochronous|tip date|tip height"):
        annotate_tree_command(
            str(trees),
            str(tmp_path / "out.tre"),
            python_only=True,
            heterochronous=True,
        )


def test_python_fallback_uses_tip_dates(tmp_path):
    trees = tmp_path / "trees.trees"
    trees.write_text(_nexus(["((A:1,B:2):1,C:3)"]), encoding="utf-8")
    result = annotate_tree_command(
        str(trees),
        str(tmp_path / "out.tre"),
        python_only=True,
        tip_heights={"A": 0.0, "B": 5.0, "C": 0.0},
    )
    assert result["height_basis"] == "tip_heights"
    assert result["root_age"] == pytest.approx(8.0)
