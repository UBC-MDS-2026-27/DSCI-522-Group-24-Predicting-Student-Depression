"""Explore the training data and save the figures and tables the report shows.

Reads the training data written by ``clean_split_data.py`` and performs the
exploratory data analysis on the training split only, so no information from
the test set leaks into the exploration. Four things are produced:

* the class balance of the target variable,
* the descriptive statistics of the numeric and of the categorical features,
* the distribution of each numeric feature by depression status,
* the distribution of each categorical feature by depression status.

Every figure is written to ``figure_to`` as a ``.png`` and every table to
``table_to`` as a ``.csv``, so the report only has to read and display them.
"""

import os
import sys
from pathlib import Path

import altair as alt
import click
import numpy as np
import pandas as pd

# let Python find the src folder, one level up from this script
sys.path.append(os.path.join(os.path.dirname(__file__), ".."))
from src.plot_categorical_distributions import plot_categorical_distributions

TARGET = "Depression"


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
    """Explore the training data and save its figures and tables."""
    # allow Altair to plot datasets with more than 5,000 rows
    alt.data_transformers.disable_max_rows()

    figure_to.mkdir(parents=True, exist_ok=True)
    table_to.mkdir(parents=True, exist_ok=True)

    train_df = pd.read_csv(training_data)
    click.echo(f"Training data: {train_df.shape[0]} rows, {train_df.shape[1]} columns")

    # --- class balance of the target variable ---
    bars = (
        alt.Chart(train_df)
        .mark_bar()
        .encode(
            x=alt.X(
                f"{TARGET}:N",
                title="Depression Status",
                axis=alt.Axis(labelAngle=0),
            ),
            y=alt.Y("count():Q", title="Count"),
            color=alt.Color(
                f"{TARGET}:N", legend=None, scale=alt.Scale(scheme="pastel1")
            ),
            tooltip=[
                alt.Tooltip(f"{TARGET}:N", title="Depression"),
                alt.Tooltip("count():Q", title="Count"),
            ],
        )
        .properties(
            width=300,
            height=250,
            title=f"Target Variable Distribution ({TARGET})",
        )
    )
    counts = bars.mark_text(align="center", baseline="bottom", dy=-4).encode(
        text="count():Q"
    )
    target_path = figure_to / "target_distribution.png"
    (bars + counts).save(str(target_path), scale_factor=2)
    click.echo(f"Saved {target_path}")

    # --- summary statistics of the numeric and categorical features ---
    numeric_path = table_to / "describe_numeric_train.csv"
    train_df.describe().to_csv(numeric_path)
    click.echo(f"Saved {numeric_path}")

    categorical_path = table_to / "describe_categorical_train.csv"
    # "str" is pandas' name for the text dtype, which is what "object" used to
    # select before pandas 3
    train_df.describe(include=["str", "category"]).to_csv(categorical_path)
    click.echo(f"Saved {categorical_path}")

    # --- distribution of each numeric feature by depression status ---
    num_cols = [
        col
        for col in train_df.select_dtypes(include=[np.number]).columns
        if col != TARGET
    ]
    click.echo(f"Numeric features: {num_cols}")

    rows = []
    for col in num_cols:
        density = (
            alt.Chart(train_df)
            .transform_density(col, as_=[col, "density"], groupby=[TARGET])
            .mark_area(opacity=0.45)
            .encode(
                x=alt.X(f"{col}:Q", title=col),
                y=alt.Y("density:Q", title="Density", stack=None),
                color=alt.Color(f"{TARGET}:N", scale=alt.Scale(scheme="set2")),
                tooltip=[
                    alt.Tooltip(f"{col}:Q", format=".2f"),
                    alt.Tooltip("density:Q", format=".4f"),
                    alt.Tooltip(f"{TARGET}:N", title="Depression"),
                ],
            )
            .properties(width=280, height=180, title=f"Normalized Density of {col}")
        )

        box = (
            alt.Chart(train_df)
            .mark_boxplot(size=40)
            .encode(
                x=alt.X(f"{TARGET}:N", title="Depression", axis=alt.Axis(labelAngle=0)),
                y=alt.Y(f"{col}:Q", scale=alt.Scale(zero=False), title=col),
                color=alt.Color(f"{TARGET}:N", scale=alt.Scale(scheme="set2")),
            )
            .properties(width=220, height=180, title=f"{col} by {TARGET}")
        )

        rows.append(alt.hconcat(density, box))

    numeric_figure_path = figure_to / "numeric_distribution.png"
    alt.vconcat(*rows).resolve_scale(color="shared").save(
        str(numeric_figure_path), scale_factor=2
    )
    click.echo(f"Saved {numeric_figure_path}")

    # --- distribution of each categorical feature by depression status ---
    cat_cols = [
        col
        for col in train_df.select_dtypes(include=["str", "category"]).columns
        if col != TARGET
    ]
    click.echo(f"Categorical features: {cat_cols}")

    categorical_figure_path = figure_to / "categorical_distribution.png"
    plot_categorical_distributions(train_df, cat_cols, target=TARGET).save(
        str(categorical_figure_path), scale_factor=2
    )
    click.echo(f"Saved {categorical_figure_path}")


if __name__ == "__main__":
    main()
