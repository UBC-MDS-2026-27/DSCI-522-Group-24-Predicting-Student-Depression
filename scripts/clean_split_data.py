"""Clean the raw student depression data and split it into training and test sets.

Reads the raw CSV exactly as downloaded, trims the column names, encodes the
binary target as 1/0, and writes an 80/20 stratified training and test split to
a folder of processed data.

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
    # the Kaggle CSV starts with a byte-order mark, so read it as "utf-8-sig";
    # reading it as plain UTF-8 would name the first column "\ufeffGender"
    df = pd.read_csv(raw_data, encoding="utf-8-sig")

    # clean any leading/trailing whitespace in column names
    df.columns = df.columns.str.strip()

    # transform the target column from string to 0/1
    df[TARGET] = df[TARGET].str.strip().map(LABELS)

    # split into 80% train and 20% test (before any EDA or preprocessing)
    train_df, test_df = train_test_split(
        df,
        test_size=TEST_SIZE,
        random_state=seed,
        stratify=df[TARGET],
    )

    data_to.mkdir(parents=True, exist_ok=True)
    train_path = data_to / TRAIN_FILENAME
    test_path = data_to / TEST_FILENAME
    train_df.to_csv(train_path, index=False)
    test_df.to_csv(test_path, index=False)

    click.echo(
        f"Raw rows: {len(df)}\n"
        f"Training rows: {len(train_df)} ({train_df[TARGET].mean():.1%} depressed) -> {train_path}\n"
        f"Test rows: {len(test_df)} ({test_df[TARGET].mean():.1%} depressed) -> {test_path}"
    )


if __name__ == "__main__":
    main()
