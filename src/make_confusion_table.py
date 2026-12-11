"""Build a labelled confusion matrix table for a binary classifier."""

import pandas as pd

ROW_NAME = "True label"
COLUMN_NAMES = {0: "Predicted no depression", 1: "Predicted depression"}


def make_confusion_table(y_true, y_pred) -> pd.DataFrame:
    """Count true against predicted 0/1 labels in a labelled 2 x 2 table.

    Both classes always appear as a row and as a column, even when a model
    predicts only one class (as a majority-class baseline does), so the tables
    of different models always line up.

    Parameters
    ----------
    y_true : array-like
        The true labels, each 0 (no depression) or 1 (depression).
    y_pred : array-like
        The predicted labels, each 0 or 1, in the same order as ``y_true``.

    Returns
    -------
    pandas.DataFrame
        A 2 x 2 table of counts. Its rows are the true labels 0 and 1 (index
        named "True label") and its columns are "Predicted no depression" and
        "Predicted depression".

    Raises
    ------
    ValueError
        If the inputs are empty, differ in length, or hold labels other
        than 0 and 1.
    """
    y_true = pd.Series(y_true).reset_index(drop=True)
    y_pred = pd.Series(y_pred).reset_index(drop=True)

    if y_true.empty or y_pred.empty:
        raise ValueError("y_true and y_pred must not be empty.")
    if len(y_true) != len(y_pred):
        raise ValueError(
            f"y_true and y_pred must be the same length, "
            f"got {len(y_true)} and {len(y_pred)}."
        )
    if not (y_true.isin([0, 1]).all() and y_pred.isin([0, 1]).all()):
        raise ValueError("y_true and y_pred must contain only the labels 0 and 1.")

    # categories with dropna=False keep a class that never occurs as a row or
    # column of zeros instead of dropping it
    table = pd.crosstab(
        pd.Categorical(y_true, categories=[0, 1]),
        pd.Categorical(y_pred, categories=[0, 1]),
        rownames=[ROW_NAME],
        colnames=[None],
        dropna=False,
    )
    return table.rename(columns=COLUMN_NAMES)
