"""Validate the raw student depression CSV and write stratified train/test splits."""
import sys
from pathlib import Path

import click
import pandas as pd
from pandas.api.types import is_float_dtype, is_integer_dtype, is_string_dtype
from sklearn.model_selection import train_test_split

from clean_split_data import LABELS, TARGET, TEST_FILENAME, TEST_SIZE, TRAIN_FILENAME
sys.path.append(str(Path(__file__).resolve().parents[1]))
from src.validate_target_prevalence import validate_target_prevalence

NUMERIC_RANGES = {
    "Age": (17, 28),
    "Current_semester": (0, 13),
    "CGPA": (0, 4),
    "Cost_without_study": (0, 32_000),
}

CATEGORY_LEVELS = {
    "Gender": {"Female", "Male"},
    "Family_background": {"Lower Middle class", "Middle class", "Rich class"},
    "Relationship_status": {"Single", "In a Relationship", "Complicated"},
    "Marital_status": {"Unmarried", "Married", "Separated"},
    "Living_style": {"Bachelor", "Family"},
    "friend_circle": {"Yes", "No"},
    "Health_condition": {"Good", "Normal", "Abnormal", "Critical"},
    "Home_division": {
        "Barisal",
        "Chittagong",
        "Dhaka",
        "Khulna",
        "Mymensingh",
        "Rajshahi",
        "Rangpur",
        "Sylhet",
    },
    TARGET: set(LABELS),
}

MAX_MISSING_SHARE = 0.0
EXPECTED_POSITIVE_SHARE = (0.20, 0.35)
CORRELATION_THRESHOLD = 0.90
CLEAN_FILENAME = "student_depression_clean.csv"


@click.command()
@click.option(
    "--raw-data",
    type=click.Path(exists=True, dir_okay=False, path_type=Path),
    required=True,
    help="Path to the raw student depression CSV.",
)
@click.option(
    "--data-to",
    type=click.Path(file_okay=False, path_type=Path),
    required=True,
    help="Directory where the validated train and test CSVs will be saved.",
)
@click.option(
    "--seed",
    type=int,
    default=42,
    show_default=True,
    help="Random seed for the stratified train/test split.",
)
def main(raw_data: Path, data_to: Path, seed: int) -> None:
    """Validate the raw data, check training correlations, and save the splits."""
    # 1. Correct file format: require a readable CSV.
    try:
        if raw_data.suffix.lower() != ".csv":
            raise ValueError("expected a .csv extension")
        data = pd.read_csv(raw_data, encoding="utf-8-sig", skip_blank_lines=False)
    except (OSError, UnicodeError, ValueError, pd.errors.ParserError) as error:
        raise click.ClickException(f"Invalid CSV format: {error}") from error

    # 2. Correct column names: allow surrounding whitespace and column reordering.
    data.columns = data.columns.str.strip()
    expected_columns = set(NUMERIC_RANGES) | set(CATEGORY_LEVELS)
    if len(data.columns) != len(expected_columns) or set(data) != expected_columns:
        missing = sorted(expected_columns - set(data))
        extra = sorted(set(data) - expected_columns)
        raise click.ClickException(
            f"Unexpected columns. Missing: {missing}. Extra: {extra}."
        )

    # 3. No empty observations: catch blank rows, including whitespace-only rows.
    data = data.replace(r"^\s*$", pd.NA, regex=True)
    if data.empty or data.isna().all(axis=1).any():
        raise click.ClickException("The CSV has no observations or has an empty row.")

    # 4. Missingness: the reference data has no missing values in any used column.
    missing_share = data.isna().mean()
    over_limit = missing_share[missing_share > MAX_MISSING_SHARE]
    if not over_limit.empty:
        raise click.ClickException(
            f"Missingness exceeds the limit: {over_limit.to_dict()}"
        )

    # 5. Correct types: check every predictor and the raw target.
    type_checks = {
        "Age": is_integer_dtype,
        "Current_semester": is_integer_dtype,
        "CGPA": is_float_dtype,
        "Cost_without_study": is_integer_dtype,
        **dict.fromkeys(CATEGORY_LEVELS, is_string_dtype),
    }
    wrong_types = [
        column for column, check in type_checks.items() if not check(data[column])
    ]
    if wrong_types:
        raise click.ClickException(f"Unexpected data types: {wrong_types}")

    # 6. No duplicate observations.
    duplicate_count = int(data.duplicated().sum())
    if duplicate_count:
        raise click.ClickException(f"Found {duplicate_count} duplicate observations.")

    # 7. No anomalous numeric values: check each numeric column's bounds.
    out_of_range = [
        column
        for column, (lower, upper) in NUMERIC_RANGES.items()
        if not data[column].between(lower, upper).all()
    ]
    if out_of_range:
        raise click.ClickException(f"Values outside expected ranges: {out_of_range}")

    # 8. Correct category levels: flag mismatches and missing expected levels.
    wrong_levels = [
        column
        for column, expected in CATEGORY_LEVELS.items()
        if set(data[column].unique()) != expected
    ]
    if wrong_levels:
        raise click.ClickException(
            f"Unexpected or missing category levels: {wrong_levels}"
        )

    # 9. Expected target distribution: the reference positive share is about 27%.
    try:
        validate_target_prevalence(data[TARGET], *EXPECTED_POSITIVE_SHARE)
    except ValueError as error:
        raise click.ClickException(str(error)) from error

    data[TARGET] = data[TARGET].map(LABELS)

    # Save the validated, encoded data in full; the report previews it and
    # quotes its size, so it must come from the pipeline, not be committed.
    data_to.mkdir(parents=True, exist_ok=True)
    data.to_csv(data_to / CLEAN_FILENAME, index=False)
    train, test = train_test_split(
        data, test_size=TEST_SIZE, random_state=seed, stratify=data[TARGET]
    )

    # Encode categories as indicators so the correlation checks cover them too.
    feature_groups = {column: train[[column]] for column in NUMERIC_RANGES}
    for column in CATEGORY_LEVELS:
        if column != TARGET:
            feature_groups[column] = pd.get_dummies(
                train[column], prefix=column, dtype=int
            )
    features = pd.concat(feature_groups.values(), axis=1)

    # 10. Target–feature correlations: flag suspicious values on training data.
    target_corr = features.corrwith(train[TARGET])
    flagged_target = target_corr[target_corr.abs() >= CORRELATION_THRESHOLD]
    if not flagged_target.empty:
        click.echo(
            f"Warning: high target–feature correlations: {flagged_target.round(3).to_dict()}",
            err=True,
        )

    # 11. Feature–feature correlations: skip indicators of the same predictor.
    feature_corr = features.corr()
    groups = list(feature_groups.values())
    flagged_pairs = {}
    for index, left_group in enumerate(groups):
        for right_group in groups[index + 1 :]:
            for left in left_group.columns:
                for right in right_group.columns:
                    value = feature_corr.loc[left, right]
                    if abs(value) >= CORRELATION_THRESHOLD:
                        flagged_pairs[f"{left} / {right}"] = round(value, 3)
    if flagged_pairs:
        click.echo(
            f"Warning: high feature–feature correlations: {flagged_pairs}", err=True
        )

    train.to_csv(data_to / TRAIN_FILENAME, index=False)
    test.to_csv(data_to / TEST_FILENAME, index=False)
    click.echo(
        f"Wrote {len(train):,} training and {len(test):,} test rows to {data_to}."
    )


if __name__ == "__main__":
    main()
