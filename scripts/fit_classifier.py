"""Fit the depression classifiers and save them with their results.

This is the script version of the "Model Training" section of
``reports/Student_Depression_Analysis.qmd``. It reads the training data written
by ``clean_split_data.py``, fits a majority-class baseline and a logistic
regression model on it, and compares them with stratified cross-validation.

The baseline is kept alongside the selected model so
``evaluate_classifier.py`` can report both on the held-out test set.

Saves the refitted models to ``--model-to/depression_classifier.pickle``, the
cross-validation scores to ``--table-to/cv_results.csv``, and the five largest
positive and five largest negative logistic regression coefficients to
``--table-to/coefficients.csv``.
"""

import os
import pickle
import sys
from pathlib import Path

import click
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.dummy import DummyClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import StratifiedKFold, cross_validate
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

# let Python find the src folder, one level up from this script
sys.path.append(os.path.join(os.path.dirname(__file__), ".."))
from src.split_feature_columns import split_feature_columns

TARGET = "Depression"
CV_FOLDS = 5
MODEL_FILENAME = "depression_classifier.pickle"
CV_FILENAME = "cv_results.csv"
COEFFICIENTS_FILENAME = "coefficients.csv"
TOP_COEFFICIENTS = 5


@click.command()
@click.option(
    "--training-data",
    type=click.Path(exists=True, dir_okay=False, path_type=Path),
    required=True,
    help="Path to the training data (.csv) written by clean_split_data.py.",
)
@click.option(
    "--columns-to-drop",
    type=str,
    default="",
    help="Comma-separated names of the features to leave out of the model.",
)
@click.option(
    "--model-to",
    type=click.Path(file_okay=False, path_type=Path),
    required=True,
    help="Folder to save the fitted model in (created if it doesn't exist).",
)
@click.option(
    "--table-to",
    type=click.Path(file_okay=False, path_type=Path),
    required=True,
    help="Folder to save the tables in (created if it doesn't exist).",
)
@click.option(
    "--seed",
    type=int,
    default=42,
    show_default=True,
    help="Seed for the cross-validation fold shuffling.",
)
def main(
    training_data: Path,
    columns_to_drop: str,
    model_to: Path,
    table_to: Path,
    seed: int,
) -> None:
    """Fit the depression classifiers and save them with their results."""
    train_df = pd.read_csv(training_data)
    if columns_to_drop:
        train_df = train_df.drop(
            columns=[
                name.strip() for name in columns_to_drop.split(",") if name.strip()
            ]
        )

    num_cols, cat_cols = split_feature_columns(train_df, target=TARGET)
    X_train = train_df.drop(columns=[TARGET])
    y_train = train_df[TARGET]

    click.echo(
        f"Training data: {train_df.shape[0]} rows, "
        f"{len(num_cols)} numeric and {len(cat_cols)} categorical features"
    )

    preprocessor = ColumnTransformer(
        [
            ("numeric", StandardScaler(), num_cols),
            ("categorical", OneHotEncoder(handle_unknown="ignore"), cat_cols),
        ]
    )

    baseline_name = "Majority-class baseline"
    logistic_models = {
        "Logistic regression": make_pipeline(
            preprocessor, LogisticRegression(max_iter=1000)
        ),
    }
    models = {
        baseline_name: DummyClassifier(strategy="most_frequent"),
        **logistic_models,
    }

    cv = StratifiedKFold(n_splits=CV_FOLDS, shuffle=True, random_state=seed)
    cv_rows = []

    for name, model in models.items():
        scores = cross_validate(
            model,
            X_train,
            y_train,
            cv=cv,
            scoring="f1",
            error_score="raise",
        )["test_score"]

        cv_rows.append(
            {
                "Model": name,
                "Mean validation F1": scores.mean(),
                "SD across folds": scores.std(ddof=1),
            }
        )

    cv_results = pd.DataFrame(cv_rows).set_index("Model")
    table_to.mkdir(parents=True, exist_ok=True)
    cv_path = table_to / CV_FILENAME
    cv_results.to_csv(cv_path, index_label="Model")
    click.echo(f"Saved {cv_path}")
    click.echo(cv_results.round(3).to_string())

    selected_name = cv_results.loc[list(logistic_models), "Mean validation F1"].idxmax()
    click.echo(f"Selected model: {selected_name}")

    # Refit each model on all of the training data before saving it, so that
    # evaluate_classifier.py can predict with it without refitting.
    model_to.mkdir(parents=True, exist_ok=True)
    fitted_models = {
        name: model.fit(X_train, y_train) for name, model in models.items()
    }
    model_path = model_to / MODEL_FILENAME
    with open(model_path, "wb") as file:
        pickle.dump(
            {"selected_model": selected_name, "fitted_models": fitted_models}, file
        )
    click.echo(f"Saved {model_path}")

    fitted_model = fitted_models[selected_name]
    preprocessor = fitted_model.named_steps["columntransformer"]
    classifier = fitted_model.named_steps["logisticregression"]

    coefficients = pd.Series(
        classifier.coef_[0],
        index=preprocessor.get_feature_names_out(),
        name="Coefficient",
    ).sort_values()

    coefficients_path = table_to / COEFFICIENTS_FILENAME
    (
        pd.concat(
            [
                coefficients.head(TOP_COEFFICIENTS),
                coefficients.tail(TOP_COEFFICIENTS),
            ]
        )
        .rename_axis("Feature")
        .to_csv(coefficients_path)
    )
    click.echo(f"Saved {coefficients_path}")


if __name__ == "__main__":
    main()
