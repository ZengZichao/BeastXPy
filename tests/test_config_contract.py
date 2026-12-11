"""Strict-configuration contracts: accepted input must never change the model.

* a GTR sixth rate other than 1.0 is rejected at Gate 0, and the emitted base
  rate is always the fixed 1.0;
* a log-space lognormal mean may be negative (only a real-space mean must be
  positive);
* the calibration-aware starting age converts a log-space mean with ``exp``;
* Poisson + non-zero offset + hyperprior is refused because BEAST cannot
  express it.
"""

from __future__ import annotations

import math
from pathlib import Path

import pytest

from beastxpy.calibration import calibration_start_age
from beastxpy.config import ConfigError, ConfigParser
from beastxpy.model import ModelAssembler
from beastxpy.models import CalibrationPoint, DistributionConfig
from beastxpy.xml_writer import write_xml


def _write(tmp_path: Path, text: str) -> Path:
    path = tmp_path / "review.yaml"
    path.write_text(text, encoding="utf-8")
    return path


def _gtr_yaml(examples_dir: Path, rates: str, mode: str = "estimated") -> str:
    text = (examples_dir / "config_subst_gtr.yaml").read_text(encoding="utf-8")
    old_block = "          mode: estimated\n          value: [1.0, 2.0, 1.0, 1.0, 2.0, 1.0]"
    new_block = f"          mode: {mode}\n          value: [{rates}]"
    assert old_block in text, "GTR rates block not found in the example"
    return text.replace(old_block, new_block, 1).replace(
        "file: primates.fasta", f"file: {examples_dir / 'primates.fasta'}"
    )


def test_gtr_sixth_rate_must_be_one(tmp_path, examples_dir):
    yaml_text = _gtr_yaml(examples_dir, "1.0, 2.0, 1.0, 1.0, 2.0, 2.5")
    with pytest.raises(ConfigError, match="rateGT|sixth"):
        ConfigParser().parse(str(_write(tmp_path, yaml_text)))


def test_gtr_sixth_rate_is_the_fixed_base(tmp_path, examples_dir):
    yaml_text = _gtr_yaml(examples_dir, "1.0, 2.0, 1.0, 1.0, 2.0, 1.0")
    config = ConfigParser().parse(str(_write(tmp_path, yaml_text)))
    params = config.partitions[0].site_model.substitution_model["rates"]["params"]
    assert len(params) == 6
    assert params[5].value == pytest.approx(1.0)
    assert params[5].estimate is False
    assert all(param.estimate is True for param in params[:5])

    xml = write_xml(ModelAssembler(config).assemble(), beast_version="1.10.4")
    assert "rateGT" not in xml
    for name in ("rateAC", "rateAG", "rateAT", "rateCG", "rateCT"):
        assert name in xml


def test_gtr_sixth_rate_cannot_be_estimated_with_another_value(tmp_path, examples_dir):
    yaml_text = _gtr_yaml(examples_dir, "1, 1, 1, 1, 1, 3", mode="fixed")
    with pytest.raises(ConfigError, match="rateGT|sixth"):
        ConfigParser().parse(str(_write(tmp_path, yaml_text)))


def _lognormal_yaml(examples_dir: Path, mean: str, mrs: str) -> str:
    text = (examples_dir / "config_calibrated_yule.yaml").read_text(encoding="utf-8")
    old = "parameters: {mean: 1.0, stdev: 0.5}"
    new = f"parameters: {{mean: {mean}, stdev: 0.5, meanInRealSpace: {mrs}}}"
    assert old in text
    return text.replace(old, new, 1).replace(
        "file: primates.fasta", f"file: {examples_dir / 'primates.fasta'}"
    )


def test_log_space_lognormal_mean_may_be_negative(tmp_path, examples_dir):
    config = ConfigParser().parse(
        str(_write(tmp_path, _lognormal_yaml(examples_dir, "-1.5", "false")))
    )
    dist = config.calibrations[0].distribution
    assert dist.parameters["mean"] == pytest.approx(-1.5)


def test_log_space_lognormal_mean_may_be_zero(tmp_path, examples_dir):
    config = ConfigParser().parse(
        str(_write(tmp_path, _lognormal_yaml(examples_dir, "0.0", "false")))
    )
    assert config.calibrations[0].distribution.parameters["mean"] == pytest.approx(0.0)


def test_real_space_lognormal_mean_must_be_positive(tmp_path, examples_dir):
    with pytest.raises(ConfigError, match="must be > 0"):
        ConfigParser().parse(str(_write(tmp_path, _lognormal_yaml(examples_dir, "-1.5", "true"))))


def _calibration(mean: float, mrs: bool, offset: float = 0.0) -> CalibrationPoint:
    return CalibrationPoint(
        name="cal",
        taxa=["A", "B"],
        distribution=DistributionConfig(
            type="lognormal",
            parameters={"mean": mean, "stdev": 0.5, "meanInRealSpace": mrs},
            offset=offset,
        ),
    )


def test_starting_age_uses_exp_for_a_log_space_mean():
    age = calibration_start_age(_calibration(3.4, mrs=False))
    assert age == pytest.approx(math.exp(3.4), rel=1e-9)


def test_starting_age_adds_the_offset_for_a_log_space_mean():
    age = calibration_start_age(_calibration(3.4, mrs=False, offset=2.0))
    assert age == pytest.approx(2.0 + math.exp(3.4), rel=1e-9)


def test_starting_age_keeps_a_real_space_mean():
    age = calibration_start_age(_calibration(3.4, mrs=True))
    assert age == pytest.approx(3.4, rel=1e-9)


def _poisson_yaml(examples_dir: Path, offset: str, with_hyperprior: bool) -> str:
    text = (examples_dir / "config_calibrated_yule.yaml").read_text(encoding="utf-8")
    old = """    distribution:
      type: lognormal
      parameters: {mean: 1.0, stdev: 0.5}
      offset: 25.0
"""
    new = f"""    distribution:
      type: poisson
      parameters: {{mean: 2.0}}
      offset: {offset}
"""
    if with_hyperprior:
        new += """    hyperpriors:
      mean:
        type: uniform
        parameters: {lower: 0.0, upper: 10.0}
"""
    assert old in text
    return text.replace(old, new, 1).replace(
        "file: primates.fasta", f"file: {examples_dir / 'primates.fasta'}"
    )


def test_poisson_hyperprior_with_nonzero_offset_is_refused(tmp_path, examples_dir):
    with pytest.raises(ConfigError, match="poisson|offset|hyperprior"):
        ConfigParser().parse(
            str(_write(tmp_path, _poisson_yaml(examples_dir, "5.0", with_hyperprior=True)))
        )


def test_poisson_hyperprior_with_zero_offset_is_allowed(tmp_path, examples_dir):
    config = ConfigParser().parse(
        str(_write(tmp_path, _poisson_yaml(examples_dir, "0.0", with_hyperprior=True)))
    )
    assert config.calibrations[0].hyperpriors["mean"].type == "uniform"
