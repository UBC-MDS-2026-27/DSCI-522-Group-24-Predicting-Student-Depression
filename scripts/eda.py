"""Explore the training data and save the figures and tables the report shows.

Reads the training data written by ``clean_split_data.py`` and performs the
exploratory data analysis on it only, so no information from the test set
leaks into the exploration. Four things are produced:

* the class balance of the target variable,
* the descriptive statistics of the numeric and of the categorical features,
* the distribution of each numeric feature by depression status,
* the distribution of each categorical feature by depression status.

Every figure is written to ``figure_to`` as a ``.png`` and every table to
``table_to`` as a ``.csv``, so the report only has to read and display them.
"""

from pathlib import Path

import altair as alt
import click
import numpy as np
import pandas as pd

TARGET = "Depression"
TARGET_LABELS = {0: "No depression", 1: "Depression"}


def load_training_data(training_data: Path, target: str = TARGET) -> pd.DataFrame:
    """Load the training data and check that it has the target column.

    Parameters
    ----------
    training_data : Path
        Path to the training data ``.csv`` written by ``clean_split_data.py``.
    target : str, optional
        Name of the target column, by default ``"Depression"``.

    Returns
    -------
    pandas.DataFrame
        The training data, with the target column recoded to 0/1.
    """
    if not training_data.is_file():
        raise click.ClickException(
            f"Training data not found at '{training_data}'. "
            "Run scripts/clean_split_data.py first."
        )

    train_df = pd.read_csv(training_data)

    if target not in train_df.columns:
        raise click.ClickException(
            f"Column '{target}' not found in '{training_data}'. "
            f"Found columns: {', '.join(map(str, train_df.columns))}."
        )

    # the splits are written with 0/1 already, but accept Yes/No as well
    if not pd.api.types.is_numeric_dtype(train_df[target]):
        train_df[target] = train_df[target].str.strip().map({"Yes": 1, "No": 0})
        if train_df[target].isna().any():
            raise click.ClickException(
                f"Column '{target}' must contain only 0/1 or Yes/No values."
            )

    return train_df


def numeric_columns(train_df: pd.DataFrame, target: str = TARGET) -> list[str]:
    """Return the names of the numeric feature columns.

    Parameters
    ----------
    train_df : pandas.DataFrame
        The training data.
    target : str, optional
        Name of the target column, by default ``"Depression"``.

    Returns
    -------
    list of str
        The numeric feature columns, without the target.
    """
    return [
        col
        for col in train_df.select_dtypes(include=[np.number]).columns
        if col != target
    ]


def categorical_columns(train_df: pd.DataFrame, target: str = TARGET) -> list[str]:
    """Return the names of the categorical feature columns.

    Parameters
    ----------
    train_df : pandas.DataFrame
        The training data.
    target : str, optional
        Name of the target column, by default ``"Depression"``.

    Returns
    -------
    list of str
        The categorical feature columns, without the target.
    """
    return [
        col
        for col in train_df.columns
        if col != target and not pd.api.types.is_numeric_dtype(train_df[col])
    ]


def plot_target_distribution(
    train_df: pd.DataFrame, figure_to: Path, target: str = TARGET
) -> Path:
    """Save a bar chart of the class balance of the target variable.

    Parameters
    ----------
    train_df : pandas.DataFrame
        The training data.
    figure_to : Path
        Folder to save the figure in. Created if it does not exist.
    target : str, optional
        Name of the target column, by default ``"Depression"``.

    Returns
    -------
    Path
        Path of the saved figure.
    """
    figure_to.mkdir(parents=True, exist_ok=True)

    bars = (
        alt.Chart(train_df)
        .mark_bar()
        .encode(
            x=alt.X(
                f"{target}:N", title="Depression Status", axis=alt.Axis(labelAngle=0)
            ),
            y=alt.Y("count():Q", title="Count"),
            color=alt.Color(
                f"{target}:N", legend=None, scale=alt.Scale(scheme="pastel1")
            ),
            tooltip=[
                alt.Tooltip(f"{target}:N", title="Depression"),
                alt.Tooltip("count():Q", title="Count"),
            ],
        )
        .properties(
            width=300,
            height=250,
            title=f"Target Variable Distribution ({target})",
        )
    )

    counts = bars.mark_text(align="center", baseline="bottom", dy=-4).encode(
        text="count():Q"
    )

    figure_path = figure_to / "target_distribution.png"
    (bars + counts).save(str(figure_path), scale_factor=2)
    return figure_path


def save_descriptive_tables(
    train_df: pd.DataFrame, table_to: Path, target: str = TARGET
) -> tuple[Path, Path]:
    """Save summary statistics of the numeric and the categorical features.

    Parameters
    ----------
    train_df : pandas.DataFrame
        The training data.
    table_to : Path
        Folder to save the tables in. Created if it does not exist.
    target : str, optional
        Name of the target column, by default ``"Depression"``. It is kept in
        the numeric table, so the table also reports the class balance.

    Returns
    -------
    tuple of Path
        Paths of the saved numeric and categorical tables, in that order.
    """
    table_to.mkdir(parents=True, exist_ok=True)

    numeric_path = table_to / "describe_numeric_train.csv"
    train_df.describe().to_csv(numeric_path)

    categorical_path = table_to / "describe_categorical_train.csv"
    train_df.describe(include=["str", "category"]).to_csv(categorical_path)

    return numeric_path, categorical_path


def plot_numeric_distribution(
    train_df: pd.DataFrame, figure_to: Path, target: str = TARGET
) -> Path:
    """Save the distribution of every numeric feature, grouped by class.

    Each row of the figure holds a density plot and a boxplot of one numeric
    feature, split by the target.

    Parameters
    ----------
    train_df : pandas.DataFrame
        The training data.
    figure_to : Path
        Folder to save the figure in. Created if it does not exist.
    target : str, optional
        Name of the target column, by default ``"Depression"``.

    Returns
    -------
    Path
        Path of the saved figure.
    """
    figure_to.mkdir(parents=True, exist_ok=True)

    rows = []
    for col in numeric_columns(train_df, target):
        density = (
            alt.Chart(train_df)
            .transform_density(col, as_=[col, "density"], groupby=[target])
            .mark_area(opacity=0.45)
            .encode(
                x=alt.X(f"{col}:Q", title=col),
                y=alt.Y("density:Q", title="Density", stack=None),
                color=alt.Color(f"{target}:N", scale=alt.Scale(scheme="set2")),
                tooltip=[
                    alt.Tooltip(f"{col}:Q", format=".2f"),
                    alt.Tooltip("density:Q", format=".4f"),
                    alt.Tooltip(f"{target}:N", title="Depression"),
                ],
            )
            .properties(width=280, height=180, title=f"Normalized Density of {col}")
        )

        box = (
            alt.Chart(train_df)
            .mark_boxplot(size=40)
            .encode(
                x=alt.X(f"{target}:N", title="Depression", axis=alt.Axis(labelAngle=0)),
                y=alt.Y(f"{col}:Q", scale=alt.Scale(zero=False), title=col),
                color=alt.Color(f"{target}:N", scale=alt.Scale(scheme="set2")),
            )
            .properties(width=220, height=180, title=f"{col} by {target}")
        )

        rows.append(alt.hconcat(density, box))

    figure_path = figure_to / "numeric_distribution.png"
    alt.vconcat(*rows).resolve_scale(color="shared").save(
        str(figure_path), scale_factor=2
    )
    return figure_path


def plot_categorical_distribution(
    train_df: pd.DataFrame, figure_to: Path, target: str = TARGET
) -> Path:
    """Save the distribution of every categorical feature, grouped by class.

    Each panel shows the target composition of the categories of one feature as
    a normalized bar chart, with a dashed rule at the overall depression rate of
    the training data for reference.

    Parameters
    ----------
    train_df : pandas.DataFrame
        The training data.
    figure_to : Path
        Folder to save the figure in. Created if it does not exist.
    target : str, optional
        Name of the target column, by default ``"Depression"``.

    Returns
    -------
    Path
        Path of the saved figure.
    """
    figure_to.mkdir(parents=True, exist_ok=True)

    overall_rate = (train_df[target] == 1).mean()

    charts = []
    for col in categorical_columns(train_df, target):
        bars = (
            alt.Chart(train_df)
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

    rows = [
        alt.hconcat(*charts[i : i + 2], spacing=50) for i in range(0, len(charts), 2)
    ]

    figure_path = figure_to / "categorical_distribution.png"
    alt.vconcat(*rows, spacing=30).resolve_scale(color="shared").save(
        str(figure_path), scale_factor=2
    )
    return figure_path


@click.command()
@click.option(
    "--training-data",
    type=click.Path(exists=True, dir_okay=False, path_type=Path),
    required=True,
    help="Path to the training data (.csv) written by clean_split_data.py.",
)
@click.option(
    "--figure-to",
    type=click.Path(file_okay=False, path_type=Path),
    required=True,
    help="Folder to save the figures in (created if it doesn't exist).",
)
@click.option(
    "--table-to",
    type=click.Path(file_okay=False, path_type=Path),
    required=True,
    help="Folder to save the tables in (created if it doesn't exist).",
)
def main(training_data: Path, figure_to: Path, table_to: Path) -> None:
    """Explore the training data and save its figures and tables.

    The exploration uses the training split only, so nothing from the test set
    is seen before the model is evaluated.
    """
    alt.data_transformers.enable("vegafusion")

    train_df = load_training_data(training_data)

    click.echo(f"Training data: {train_df.shape[0]} rows, {train_df.shape[1]} columns")
    click.echo(
        f"Numeric features: {len(numeric_columns(train_df))}, "
        f"categorical features: {len(categorical_columns(train_df))}"
    )

    figure_path = plot_target_distribution(train_df, figure_to)
    click.echo(f"Saved {figure_path}")

    numeric_path, categorical_path = save_descriptive_tables(train_df, table_to)
    click.echo(f"Saved {numeric_path}")
    click.echo(f"Saved {categorical_path}")

    figure_path = plot_numeric_distribution(train_df, figure_to)
    click.echo(f"Saved {figure_path}")

    figure_path = plot_categorical_distribution(train_df, figure_to)
    click.echo(f"Saved {figure_path}")


if __name__ == "__main__":
    main()