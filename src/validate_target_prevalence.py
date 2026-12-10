"""Validate the positive-class share of binary Yes/No labels."""

import pandas as pd


def validate_target_prevalence(
    labels: pd.Series, lower: float, upper: float
) -> float:
    """Return the share of Yes labels when it falls within the expected range.

    Args:
        labels: Nonempty Series containing only Yes and No labels.
        lower: Minimum acceptable share, inclusive.
        upper: Maximum acceptable share, inclusive.

    Returns:
        The share of observations labeled Yes, as a float from 0 to 1.

    Raises:
        ValueError: If the labels, bounds, or observed share are invalid.
    """
    if not 0 <= lower <= upper <= 1:
        raise ValueError("Expected bounds must satisfy 0 <= lower <= upper <= 1.")
    if labels.empty or not labels.isin(["Yes", "No"]).all():
        raise ValueError("Expected a nonempty series containing only Yes and No.")

    positive_share = float(labels.eq("Yes").mean())
    if not lower <= positive_share <= upper:
        raise ValueError(
            f"Depression prevalence {positive_share:.1%} is outside "
            f"the expected range of {lower:.0%} to {upper:.0%}."
        )
    return positive_share