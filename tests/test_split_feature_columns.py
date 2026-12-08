import pandas as pd
import pytest

from src.split_feature_columns import split_feature_columns


def mixed_frame():
    """A small frame with two numeric features, one text feature and a target."""
    return pd.DataFrame(
        {
            "Age": [21, 30, 25],
            "CGPA": [7.5, 8.0, 9.1],
            "Gender": ["Male", "Female", "Male"],
            "Depression": [0, 1, 0],
        }
    )


# Normal cases


def test_splits_numeric_and_categorical_columns():
    numeric, categorical = split_feature_columns(mixed_frame(), target="Depression")
    assert numeric == ["Age", "CGPA"]
    assert categorical == ["Gender"]


def test_target_is_left_out_of_both_lists():
    numeric, categorical = split_feature_columns(mixed_frame(), target="Depression")
    assert "Depression" not in numeric
    assert "Depression" not in categorical


def test_column_order_is_preserved():
    frame = pd.DataFrame({"b": [1.0], "a": ["x"], "c": [2], "y": [0]})
    assert split_feature_columns(frame, target="y") == (["b", "c"], ["a"])


def test_category_dtype_is_categorical_not_numeric():
    frame = pd.DataFrame(
        {"cat": pd.Categorical(["a", "b"]), "num": [1.0, 2.0], "y": [0, 1]}
    )
    assert split_feature_columns(frame, target="y") == (["num"], ["cat"])


def test_input_frame_is_not_modified():
    frame = mixed_frame()
    columns_before = list(frame.columns)
    split_feature_columns(frame, target="Depression")
    assert list(frame.columns) == columns_before


# Edge cases


def test_frame_with_only_the_target_returns_two_empty_lists():
    frame = pd.DataFrame({"Depression": [0, 1]})
    assert split_feature_columns(frame, target="Depression") == ([], [])


def test_frame_with_no_numeric_features_returns_empty_numeric_list():
    frame = pd.DataFrame({"Gender": ["Male", "Female"], "Depression": [0, 1]})
    numeric, categorical = split_feature_columns(frame, target="Depression")
    assert numeric == []
    assert categorical == ["Gender"]


# Error cases


def test_missing_target_column_raises_key_error():
    with pytest.raises(KeyError, match="NotAColumn"):
        split_feature_columns(mixed_frame(), target="NotAColumn")


def test_non_data_frame_input_raises_type_error():
    with pytest.raises(TypeError, match="pandas data frame"):
        split_feature_columns([1, 2, 3], target="Depression")
