"""Clean the raw student depression data and split it into training and test sets.

Reads the raw CSV exactly as downloaded (it is UTF-8 with a byte-order mark),
trims column names, encodes the binary target as 1/0, and writes an 80/20
stratified training and test split to a folder of processed data.

The split happens before any exploratory analysis or modelling, and the test
set must not be used again until the model is evaluated on it. The eleven data
validation checks from the Milestone 3 checklist are added by a separate
script, so they are deliberately not duplicated here.
"""

from pathlib import Path

import click
import pandas as pd
from sklearn.model_selection import train_test_split

TARGET = "Depression"
TEST_SIZE = 0.20
TRAIN_FILENAME = "depression_train.csv"
TEST_FILENAME = "depression_test.csv"
LABELS = {"Yes": 1, "No": 0}


def load_raw_data(raw_data: Path) -> pd.DataFrame:
    """Read the raw dataset, keeping its column names and blank lines intact.

    The Kaggle CSV starts with a byte-order mark, so it is read as
    "utf-8-sig"; reading it as plain UTF-8 would make the first column name
    "\\ufeffGender". Blank lines are kept so that a later validation check can
    notice them.

    Args:
        raw_data: Path to the raw CSV file.

    Returns:
        The dataset as a dataframe, unchanged apart from any blank lines that
        pandas reads as empty rows.

    Raises:
        click.ClickException: If the file is not a readable CSV file.
    """
    try:
        return pd.read_csv(
            raw_data,
            encoding="utf-8-sig",
            skip_blank_lines=False,
        )
    except (pd.errors.ParserError, pd.errors.EmptyDataError, UnicodeDecodeError) as error:
        raise click.ClickException(
            f"Could not read {raw_data} as a CSV file: {error}"
        ) from error


def clean_data(raw_df: pd.DataFrame) -> pd.DataFrame:
    """Trim column names and encode the target column as integers.

    Whitespace is stripped from the column names, and the Depression column is
    mapped from {"Yes", "No"} to {1, 0}. No rows or columns are dropped, so the
    training and test sets keep all the features as collected.
    (Column-name, missing-value, duplicate and category checks belong to the
    data validation script, not here.)

    Args:
        raw_df: Dataframe returned by load_raw_data.

    Returns:
        A copy of raw_df with trimmed column names and an integer Depression
        column that only contains 0 and 1.

    Raises:
        click.ClickException: If there is no Depression column, or if any of
            its values is not "Yes" or "No".
    """
    df = raw_df.copy()
    df.columns = df.columns.str.strip()

    if TARGET not in df.columns:
        raise click.ClickException(
            f"Expected a '{TARGET}' column, but found these columns: "
            f"{', '.join(df.columns)}"
        )

    labels = df[TARGET].astype("string").str.strip()
    df[TARGET] = labels.map(LABELS)
    unrecognized = labels[df[TARGET].isna()].unique()
    if len(unrecognized) > 0:
        raise click.ClickException(
            f"Expected '{TARGET}' values to be 'Yes' or 'No', but found: "
            f"{', '.join(map(repr, unrecognized))}"
        )

    df[TARGET] = df[TARGET].astype(int)
    return df


def split_data(df: pd.DataFrame, seed: int) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Split the data into stratified training and test sets.

    This is the golden rule of the project: the split happens before any
    exploratory analysis, summary statistics, or preprocessing, and the test
    set stays untouched until the final evaluation. Stratification keeps the
    proportion of depressed students the same in both sets.

    Args:
        df: Cleaned dataframe with the encoded Depression column.
        seed: Random seed for the split, so the same data and seed always give
            the same two sets.

    Returns:
        A tuple (train_df, test_df), with 80% and 20% of the rows respectively.
    """
    train_df, test_df = train_test_split(
        df,
        test_size=TEST_SIZE,
        stratify=df[TARGET],
        random_state=seed,
    )
    return train_df, test_df


def save_splits(
    train_df: pd.DataFrame, test_df: pd.DataFrame, data_to: Path
) -> tuple[Path, Path]:
    """Write the training and test sets to CSV files.

    The files are named after their role, not their position in a list, so the
    next scripts can name the file they read directly.

    Args:
        train_df: Training portion of the data.
        test_df: Test portion of the data.
        data_to: Folder to save the files in. It is created if it does not
            exist.

    Returns:
        A tuple (train_path, test_path) with the paths of the two written
        files, data_to / "depression_train.csv" and
        data_to / "depression_test.csv".
    """
    data_to.mkdir(parents=True, exist_ok=True)
    train_path = data_to / TRAIN_FILENAME
    test_path = data_to / TEST_FILENAME
    train_df.to_csv(train_path, index=False)
    test_df.to_csv(test_path, index=False)
    return train_path, test_path


@click.command()
@click.option(
    "--raw-data",
    type=click.Path(exists=True, dir_okay=False, path_type=Path),
    required=True,
    help="Path to the raw data file (Student_Depression_Dataset.csv).",
)
@click.option(
    "--data-to",
    type=click.Path(file_okay=False, path_type=Path),
    required=True,
    help="Folder to save the training and test data in "
    "(created if it doesn't exist).",
)
@click.option(
    "--seed",
    type=int,
    default=42,
    show_default=True,
    help="Random seed for the stratified 80/20 split. The default reproduces "
    "the numbers in the current report.",
)
def main(raw_data: Path, data_to: Path, seed: int) -> None:
    """Clean the raw data and split it into training and test sets."""
    raw_df = load_raw_data(raw_data)
    clean_df = clean_data(raw_df)
    train_df, test_df = split_data(clean_df, seed)
    train_path, test_path = save_splits(train_df, test_df, data_to)

    click.echo(
        f"Raw rows: {len(clean_df)}\n"
        f"Training rows: {len(train_df)} ({train_df[TARGET].mean():.1%} depressed)\n"
        f"Test rows: {len(test_df)} ({test_df[TARGET].mean():.1%} depressed)\n"
        f"Wrote {train_path} and {test_path}."
    )


if __name__ == "__main__":
    main()