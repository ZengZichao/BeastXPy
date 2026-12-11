"""Model-comparison contracts: a partial seed set is never an overall result.

One successful seed out of several must not mark a model ``ok`` or produce a
Bayes factor, and ``compare`` must report ``not_computable`` rather than a
nominal sample count when an ESS or the standard error cannot be estimated.
"""

from __future__ import annotations

import math

import numpy as np
import pytest

from beastxpy import compare as M


def _seed(seed: int, status: str, log_ml=None, se=None) -> M.SeedResult:
    return M.SeedResult(seed=seed, status=status, log_ml=log_ml, se=se)


def test_partial_seed_set_is_marked_partial_and_reports_components():
    runs = [
        _seed(1, M.STATUS_OK, -10.0, 0.5),
        _seed(2, M.STATUS_OK, -10.2, 0.5),
        _seed(3, M.STATUS_FAILED),
    ]
    combo = M._combine_seed_estimates(runs)
    assert combo.n_ok == 2
    assert combo.n_total == 3
    assert combo.partial is True
    assert combo.mean == pytest.approx(-10.1)
    assert combo.se_within == pytest.approx(math.sqrt(0.25 + 0.25) / 2.0)
    assert combo.se_between is not None
    assert combo.se == pytest.approx(max(combo.se_within, combo.se_between))


def test_between_seed_spread_carries_the_error_when_within_is_zero():
    runs = [_seed(1, M.STATUS_OK, -10.0, 0.0), _seed(2, M.STATUS_OK, -20.0, 0.0)]
    combo = M._combine_seed_estimates(runs)
    assert combo.se_within == pytest.approx(0.0)
    assert combo.se_between == pytest.approx(math.sqrt(((5.0) ** 2 + (5.0) ** 2) / 1.0 / 2.0))
    assert combo.se == pytest.approx(combo.se_between)


def test_all_seeds_ok_is_not_partial():
    combo = M._combine_seed_estimates(
        [_seed(1, M.STATUS_OK, -1.0, 0.1), _seed(2, M.STATUS_OK, -1.2, 0.1)]
    )
    assert combo.partial is False
    assert combo.n_ok == combo.n_total == 2


def test_pairwise_bayes_factor_is_refused_for_a_partial_model():
    common = dict(
        config="cfg.yaml",
        method="path_sampling",
        workdir=".",
        chain_length=100,
        path_steps=10,
        seeds=[1, 2],
        beast_version="1.10.4",
    )
    partial = M.ModelResult(name="partial", status=M.STATUS_PARTIAL, log_ml=-10.0, se=0.4, **common)
    ok = M.ModelResult(name="ok", status=M.STATUS_OK, log_ml=-11.0, se=0.4, **common)
    pairs = M.pairwise_log_bayes_factors([partial, ok])
    assert pairs[0]["log_bf"] is None
    assert pairs[0]["status"] == M.STATUS_PARTIAL
    assert "partial" in (pairs[0]["reason"] or "").lower()


def test_partial_model_prevents_the_compared_verdict():
    environment = M.BeagleEnvironment(beast_version="1.10.4")
    models = [
        M.ModelResult(
            name="partial",
            config="a.yaml",
            method="path_sampling",
            workdir=".",
            chain_length=100,
            path_steps=10,
            seeds=[1, 2],
            beast_version="1.10.4",
            status=M.STATUS_PARTIAL,
            log_ml=-10.0,
            se=0.4,
        )
    ]
    envelope = M.build_compare_envelope(
        method="path_sampling",
        workdir=__import__("pathlib").Path("."),
        models=models,
        comparability=[],
        comparable=True,
        environment=environment,
        chain_length=100,
        path_steps=10,
        path_scheme="default",
        seeds=[1, 2],
        beast_version="1.10.4",
        configs=[__import__("pathlib").Path("a.yaml")],
    )
    assert envelope["verdict"] == "partial"


def test_path_step_ess_is_not_invented():
    assert M._effective_sizes([1.0, 2.0, 3.0]) is None
    assert M._effective_sizes([np.nan] * 20) is None
    assert M._effective_sizes([float("inf")] * 20) is None


def test_standard_error_is_unknown_when_any_bin_is_too_short():
    bins = {0.0: [1.0, 2.0, 3.0], 1.0: [1.0, 2.0, 3.0, 4.0, 5.0]}
    assert M.estimate_standard_error(bins, M.METHOD_PATH_SAMPLING) is None
