"""Tests for the target prevalence validator."""

import pandas as pd
import pytest

from src.validate_target_prevalence import validate_target_prevalence


def test_returns_share_for_one_yes_out_of_four():
    labels = pd.Series(["Yes", "No", "No", "No"])

    result = validate_target_prevalence(labels, lower=0.20, upper=0.35)

    assert result == pytest.approx(0.25)


def test_returns_share_for_two_yes_out_of_six():
    labels = pd.Series(["No", "Yes", "No", "No", "Yes", "No"])

    result = validate_target_prevalence(labels, lower=0.20, upper=0.35)

    assert result == pytest.approx(2 / 6)


def test_accepts_share_at_inclusive_lower_bound():
    labels = pd.Series(["Yes", "No", "No", "No", "No"])

    result = validate_target_prevalence(labels, lower=0.20, upper=0.35)

    assert result == pytest.approx(0.20)


def test_rejects_share_outside_expected_range():
    labels = pd.Series(["Yes", "Yes", "No", "No"])

    with pytest.raises(ValueError, match="outside the expected range"):
        validate_target_prevalence(labels, lower=0.20, upper=0.35)