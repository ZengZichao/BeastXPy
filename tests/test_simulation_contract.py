"""Simulation-harness contracts: seeds and tree burn-in are explicit.

The alignment seed is recorded per truth cell and per replicate, it is distinct
from the MCMC seeds, and the tree burn-in is derived from the actual tree count
and the assessment's effective burn-in fraction.
"""

from __future__ import annotations

import importlib.util
from pathlib import Path


def _module():
    path = Path(__file__).resolve().parent.parent / "tools" / "simulate_end_to_end.py"
    spec = importlib.util.spec_from_file_location("simulate_end_to_end", path)
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


def test_alignment_seed_is_recorded_per_truth_and_replicate():
    module = _module()
    first = module.alignment_seed(20261022, 0.30, 0)
    second = module.alignment_seed(20261022, 0.30, 1)
    other = module.alignment_seed(20261022, 0.15, 0)
    assert first == 20261022 + 300
    assert second == first + module.REPLICATE_SEED_STRIDE
    assert other == 20261022 + 150
    assert len({first, second, other}) == 3


def test_tree_burnin_uses_the_actual_tree_count():
    module = _module()
    assert module.tree_burnin_count(100, 0.1) == 10
    assert module.tree_burnin_count(1, 0.1) == 0
    assert module.tree_burnin_count(0, 0.1) == 0
    assert module.tree_burnin_count(2001, 0.0999) == 199
