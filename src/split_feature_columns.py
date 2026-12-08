"""Split a data frame's columns into its numeric and categorical feature names."""

import pandas as pd


def split_feature_columns(df, target):
    """Split a data frame's columns into numeric and categorical feature names.

    The target column is left out of both lists, so the two lists together are
    exactly the features a model can use.

    Parameters
    ----------
    df : pandas.DataFrame
        The data frame to split the columns of.
    target : str
        Name of the target column. It is not a feature, so it is left out.

    Returns
    -------
    tuple of (list of str, list of str)
        The names of the numeric features and of the categorical features, each
        in the order the columns appear in `df`.

    Raises
    ------
    TypeError
        If `df` is not a pandas data frame.
    KeyError
        If `target` is not a column of `df`.

    Examples
    --------
    >>> import pandas as pd
    >>> frame = pd.DataFrame({"age": [21, 30], "city": ["A", "B"], "y": [0, 1]})
    >>> split_feature_columns(frame, target="y")
    (['age'], ['city'])
    """
    if not isinstance(df, pd.DataFrame):
        raise TypeError(f"df must be a pandas data frame, not {type(df).__name__}.")
    if target not in df.columns:
        raise KeyError(f"{target} is not a column of df.")

    features = [column for column in df.columns if column != target]
    numeric = [
        column for column in features if pd.api.types.is_numeric_dtype(df[column])
    ]
    categorical = [column for column in features if column not in numeric]
    return numeric, categorical
