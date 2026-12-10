import altair as alt
import pandas as pd
import pytest

from src.plot_categorical_distributions import plot_categorical_distributions


def sample_frame():
    """A small synthetic data frame with categorical features and a binary target."""
    return pd.DataFrame(
        {
            "Gender": ["Male", "Female", "Male", "Female"],
            "Living_style": ["Bachelor", "Family", "Family", "Bachelor"],
            "Family_background": [
                "Middle class",
                "Rich class",
                "Middle class",
                "Lower Middle class",
            ],
            "Depression": [1, 0, 1, 0],
        }
    )


# Normal cases


def test_returns_two_column_vconcat_grid():
    chart = plot_categorical_distributions(
        sample_frame(), ["Gender", "Living_style", "Family_background"]
    )
    spec = chart.to_dict()
    assert isinstance(chart, alt.VConcatChart)
    assert len(spec["vconcat"]) == 2
    assert len(spec["vconcat"][0]["hconcat"]) == 2
    assert len(spec["vconcat"][1]["hconcat"]) == 1


def test_underscores_are_replaced_in_subplot_titles():
    chart = plot_categorical_distributions(
        sample_frame(), ["Living_style", "Family_background"]
    )
    spec = chart.to_dict()
    titles = [sub["title"] for sub in spec["vconcat"][0]["hconcat"]]
    assert titles == ["Living style", "Family background"]


def test_input_frame_is_not_modified():
    frame = sample_frame()
    snapshot = frame.copy()
    plot_categorical_distributions(frame, ["Gender", "Living_style"])
    pd.testing.assert_frame_equal(frame, snapshot)


# Edge cases


def test_single_categorical_column_produces_one_row():
    chart = plot_categorical_distributions(sample_frame(), ["Gender"])
    spec = chart.to_dict()
    assert len(spec["vconcat"]) == 1
    assert len(spec["vconcat"][0]["hconcat"]) == 1


def test_all_zero_target_builds_valid_chart():
    frame = sample_frame()
    frame["Depression"] = 0
    chart = plot_categorical_distributions(frame, ["Gender"])
    assert isinstance(chart, alt.VConcatChart)


# Error cases


def test_empty_cat_cols_raises_value_error():
    with pytest.raises(ValueError, match="at least one column"):
        plot_categorical_distributions(sample_frame(), [])


def test_empty_dataframe_raises_value_error():
    empty = sample_frame().iloc[0:0]
    with pytest.raises(ValueError, match="at least one row"):
        plot_categorical_distributions(empty, ["Gender"])


def test_missing_feature_column_raises_key_error():
    with pytest.raises(KeyError, match="NotAColumn"):
        plot_categorical_distributions(sample_frame(), ["NotAColumn"])


def test_missing_target_column_raises_key_error():
    with pytest.raises(KeyError, match="MissingTarget"):
        plot_categorical_distributions(
            sample_frame(), ["Gender"], target="MissingTarget"
        )


def test_non_dataframe_input_raises_type_error():
    with pytest.raises(TypeError, match="pandas DataFrame"):
        plot_categorical_distributions({"Gender": ["Male"]}, ["Gender"])


def test_string_cat_cols_raises_type_error():
    with pytest.raises(TypeError, match="cat_cols must be"):
        plot_categorical_distributions(sample_frame(), "Gender")
