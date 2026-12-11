"""Tests for make_confusion_table."""

import pandas as pd
import pytest

from src.make_confusion_table import make_confusion_table

COLUMNS = ["Predicted no depression", "Predicted depression"]


def expected_table(rows):
    """Build the table make_confusion_table should return for 2 x 2 counts."""
    return pd.DataFrame(
        rows, index=pd.CategoricalIndex([0, 1], name="True label"), columns=COLUMNS
    )


def test_counts_each_cell_for_mixed_predictions():
    y_true = [0, 0, 0, 1, 1]
    y_pred = [0, 1, 0, 1, 0]

    result = make_confusion_table(y_true, y_pred)

    assert result.to_numpy().tolist() == [[2, 1], [1, 1]]
    assert list(result.columns) == COLUMNS
    assert result.index.name == "True label"


def test_accepts_pandas_series_with_a_shuffled_index():
    # labels kept from a train/test split have a non-default index
    y_true = pd.Series([1, 1, 0, 0], index=[10, 3, 7, 1])
    y_pred = [1, 1, 0, 0]

    result = make_confusion_table(y_true, y_pred)

    assert result.to_numpy().tolist() == [[2, 0], [0, 2]]


def test_keeps_both_columns_when_only_one_class_is_predicted():
    # a majority-class baseline predicts 0 for everyone
    y_true = [0, 1, 1, 0]
    y_pred = [0, 0, 0, 0]

    result = make_confusion_table(y_true, y_pred)

    assert result.shape == (2, 2)
    assert result.to_numpy().tolist() == [[2, 0], [2, 0]]


def test_keeps_both_rows_for_a_single_observation():
    result = make_confusion_table([1], [1])

    assert result.to_numpy().tolist() == [[0, 0], [0, 1]]


def test_rejects_inputs_of_different_lengths():
    with pytest.raises(ValueError, match="same length"):
        make_confusion_table([0, 1, 1], [0, 1])


def test_rejects_labels_other_than_zero_and_one():
    with pytest.raises(ValueError, match="only the labels 0 and 1"):
        make_confusion_table(["No", "Yes"], ["No", "No"])


def test_rejects_empty_inputs():
    with pytest.raises(ValueError, match="must not be empty"):
        make_confusion_table([], [])
