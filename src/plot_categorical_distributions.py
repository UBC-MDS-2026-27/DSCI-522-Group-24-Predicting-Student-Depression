"""Build a grid of normalized stacked bar charts for categorical features."""

import altair as alt
import pandas as pd


def plot_categorical_distributions(df, cat_cols, target="Depression"):
    """Plot each categorical feature's distribution by binary target status.

    Creates a two-column grid of normalized horizontal stacked bar charts,
    each overlaid with a dashed vertical line at the overall positive rate.

    Parameters
    ----------
    df : pandas.DataFrame
        Training data containing the categorical features and binary target.
    cat_cols : list of str or tuple of str
        Names of categorical feature columns to plot.
    target : str, default="Depression"
        Name of the binary (0/1) target column.

    Returns
    -------
    altair.VConcatChart
        Combined Altair chart with a shared color scale across subplots.

    Raises
    ------
    TypeError
        If `df` is not a pandas DataFrame or `cat_cols` is not a sequence of
        column names.
    ValueError
        If `df` is empty or `cat_cols` is empty.
    KeyError
        If `target` or any column in `cat_cols` is missing from `df`.
    """
    if not isinstance(df, pd.DataFrame):
        raise TypeError(f"df must be a pandas DataFrame, not {type(df).__name__}.")
    if isinstance(cat_cols, str) or not isinstance(cat_cols, (list, tuple, pd.Index)):
        raise TypeError(
            "cat_cols must be a list, tuple, or Index of column names, "
            f"not {type(cat_cols).__name__}."
        )
    if df.empty:
        raise ValueError("df must contain at least one row.")
    if len(cat_cols) == 0:
        raise ValueError("cat_cols must contain at least one column.")
    if target not in df.columns:
        raise KeyError(f"{target} is not a column of df.")

    missing = [col for col in cat_cols if col not in df.columns]
    if missing:
        raise KeyError(f"Columns not found in df: {missing}")

    overall_rate = (df[target] == 1).mean()

    charts = []
    for col in cat_cols:
        bars = (
            alt.Chart(df)
            .mark_bar(height=22)
            .encode(
                y=alt.Y(f"{col}:N", title=None, sort="-x"),
                x=alt.X(
                    "count():Q",
                    stack="normalize",
                    axis=alt.Axis(format="%", title="Percentage (%)"),
                ),
                color=alt.Color(
                    f"{target}:N",
                    scale=alt.Scale(domain=[1, 0], range=["#fc8d62", "#66c2a5"]),
                ),
                order=alt.Order(f"{target}:N", sort="descending"),
                tooltip=[col, target, "count()"],
            )
        )
        rule = (
            alt.Chart(pd.DataFrame({"overall_rate": [overall_rate]}))
            .mark_rule(strokeDash=[4, 4], size=1.5)
            .encode(x="overall_rate:Q")
        )
        charts.append(
            (bars + rule).properties(
                width=260,
                height=alt.Step(30),
                title=col.replace("_", " "),
            )
        )

    chart_rows = [
        alt.hconcat(*charts[i : i + 2], spacing=50) for i in range(0, len(charts), 2)
    ]
    return alt.vconcat(*chart_rows, spacing=30).resolve_scale(color="shared")
