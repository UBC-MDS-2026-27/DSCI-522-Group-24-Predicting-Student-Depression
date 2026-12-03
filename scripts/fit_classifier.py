"""Fit the depression classifiers and save the fitted models and results.

Reads the training data written by ``clean_split_data.py``, fits a
majority-class baseline and a logistic regression model on it, and compares
them with stratified cross-validation. The logistic regression is the model
that gets tuned and kept; the baseline is kept too, so
``evaluate_classifier.py`` can report both on the test set.

Saves the fitted models as a ``.pickle`` in ``model_to``, the cross-validation
scores to ``table_to/cv_results.csv``, and the largest positive and negative
logistic regression coefficients to ``table_to/coefficients.csv``.
"""

import pickle
from pathlib import Path

import click
import pandas as pd
from sklearn.base import BaseEstimator
from sklearn.compose import ColumnTransformer
from sklearn.dummy import DummyClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import StratifiedKFold, cross_validate
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

TARGET = "Depression"
CV_FOLDS = 5
BASELINE_NAME = "Majority-class baseline"
LOGISTIC_NAME = "Logistic regression"
MODEL_FILENAME = "depression_classifier.pickle"
CV_FILENAME = "cv_results.csv"
COEFFICIENTS_FILENAME = "coefficients.csv"
TOP_COEFFICIENTS = 5


def load_training_data(
    training_data: Path, target: str = TARGET, columns_to_drop: str = ""
) -> pd.DataFrame:
    """Load the training data and optionally drop features from it.

    Parameters
    ----------
    training_data : Path
        Path to the training data ``.csv`` written by ``clean_split_data.py``.
    target : str, optional
        Name of the target column, by default ``"Depression"``.
    columns_to_drop : str, optional
        Comma-separated names of the features to leave out of the model, by
        default ``""`` (drop nothing).

    Returns
    -------
    pandas.DataFrame
        The training data, without any dropped columns.

    Raises
    ------
    click.ClickException
        If the file is missing, the target column is absent, or a name in
        ``columns_to_drop`` is not a column of the training data.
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

    if columns_to_drop:
        drop_names = [
            name.strip() for name in columns_to_drop.split(",") if name.strip()
        ]
        unknown = [name for name in drop_names if name not in train_df.columns]
        if unknown:
            raise click.ClickException(
                f"Cannot drop unknown columns: {', '.join(unknown)}. "
                f"Found columns: {', '.join(map(str, train_df.columns))}."
            )
        if target in drop_names:
            raise click.ClickException(f"Cannot drop the target column '{target}'.")
        train_df = train_df.drop(columns=drop_names)

    return train_df


def build_preprocessor(
    numeric_columns: list[str], categorical_columns: list[str]
) -> ColumnTransformer:
    """Build the feature preprocessing steps shared by every model.

    Numeric features are standardized; categorical features are one-hot
    encoded. Both are fitted inside the pipeline, so during cross-validation
    each fold learns its scaling and encoding from its own training part only.

    Parameters
    ----------
    numeric_columns : list of str
        Names of the numeric feature columns.
    categorical_columns : list of str
        Names of the categorical feature columns.

    Returns
    -------
    sklearn.compose.ColumnTransformer
        The preprocessing steps, ready to be the first step of a pipeline.
    """
    return ColumnTransformer(
        [
            ("numeric", StandardScaler(), numeric_columns),
            (
                "categorical",
                OneHotEncoder(handle_unknown="ignore"),
                categorical_columns,
            ),
        ]
    )


def build_models(preprocessor: ColumnTransformer) -> dict[str, BaseEstimator]:
    """Build the candidate models, with the preprocessor as their first step.

    Parameters
    ----------
    preprocessor : sklearn.compose.ColumnTransformer
        The preprocessing steps, shared by the models.

    Returns
    -------
    dict
        Model name to unfitted model, including the majority-class baseline.
    """
    return {
        BASELINE_NAME: DummyClassifier(strategy="most_frequent"),
        LOGISTIC_NAME: make_pipeline(preprocessor, LogisticRegression(max_iter=1000)),
    }


def cross_validate_models(
    models: dict[str, BaseEstimator],
    train_df: pd.DataFrame,
    seed: int,
    target: str = TARGET,
    cv_folds: int = CV_FOLDS,
) -> pd.DataFrame:
    """Compare the models with stratified cross-validation on the F1 score.

    Parameters
    ----------
    models : dict
        Model name to unfitted model.
    train_df : pandas.DataFrame
        The training data.
    seed : int
        Seed for the shuffling of the folds, so the scores repeat.
    target : str, optional
        Name of the target column, by default ``"Depression"``.
    cv_folds : int, optional
        Number of stratified folds, by default ``5``.

    Returns
    -------
    pandas.DataFrame
        One row per model, indexed by model name, with the mean validation F1
        score and its standard deviation across folds.
    """
    features = train_df.drop(columns=[target])
    labels = train_df[target]
    cv = StratifiedKFold(n_splits=cv_folds, shuffle=True, random_state=seed)

    rows = []
    for name, model in models.items():
        scores = cross_validate(
            model,
            features,
            labels,
            cv=cv,
            scoring="f1",
            error_score="raise",
        )["test_score"]
        rows.append(
            {
                "Model": name,
                "Mean validation F1": scores.mean(),
                "SD across folds": scores.std(ddof=1),
            }
        )

    return pd.DataFrame(rows).set_index("Model")


def select_best_model(cv_results: pd.DataFrame, candidates: list[str]) -> str:
    """Return the candidate with the highest mean validation F1 score.

    Parameters
    ----------
    cv_results : pandas.DataFrame
        The cross-validation results from :func:`cross_validate_models`.
    candidates : list of str
        Names of the models to choose from. The baseline is usually left out.

    Returns
    -------
    str
        The name of the best candidate model.
    """
    available = [name for name in candidates if name in cv_results.index]
    if not available:
        raise click.ClickException(
            "No candidate models were found in the cross-validation results."
        )
    return cv_results.loc[available, "Mean validation F1"].idxmax()


def save_models(
    models: dict[str, BaseEstimator],
    selected_name: str,
    train_df: pd.DataFrame,
    model_to: Path,
    target: str = TARGET,
) -> Path:
    """Fit the models on all of the training data and save them to a pickle.

    Parameters
    ----------
    models : dict
        Model name to unfitted model.
    selected_name : str
        Name of the model chosen by :func:`select_best_model`.
    train_df : pandas.DataFrame
        The training data.
    model_to : Path
        Folder to save the model in. Created if it does not exist.
    target : str, optional
        Name of the target column, by default ``"Depression"``.

    Returns
    -------
    Path
        Path of the saved pickle, a dict with the name of the selected model
        and the models refitted to all of the training data.
    """
    model_to.mkdir(parents=True, exist_ok=True)

    features = train_df.drop(columns=[target])
    labels = train_df[target]
    fitted_models = {
        name: model.fit(features, labels) for name, model in models.items()
    }

    model_path = model_to / MODEL_FILENAME
    with open(model_path, "wb") as file:
        pickle.dump(
            {"selected_model": selected_name, "fitted_models": fitted_models}, file
        )

    return model_path


def save_coefficients(
    fitted_model: BaseEstimator,
    table_to: Path,
    top_n: int = TOP_COEFFICIENTS,
) -> Path:
    """Save the largest positive and negative logistic regression coefficients.

    Parameters
    ----------
    fitted_model : sklearn.base.BaseEstimator
        A fitted pipeline with a preprocessing step and a linear classifier.
    table_to : Path
        Folder to save the table in. Created if it does not exist.
    top_n : int, optional
        How many coefficients to keep at each end, by default ``5``.

    Returns
    -------
    Path
        Path of the saved table, sorted from the most negative coefficient to
        the most positive one.

    Raises
    ------
    click.ClickException
        If the model has no coefficients, for example the dummy baseline.
    """
    table_to.mkdir(parents=True, exist_ok=True)

    if not hasattr(fitted_model[-1], "coef_"):
        raise click.ClickException(
            "The selected model has no coefficients to save. "
            "This script expects the logistic regression to be selected."
        )

    coefficients = pd.Series(
        fitted_model[-1].coef_[0],
        index=fitted_model[:-1].get_feature_names_out(),
        name="Coefficient",
    ).sort_values()

    table_path = table_to / COEFFICIENTS_FILENAME
    (
        pd.concat([coefficients.head(top_n), coefficients.tail(top_n)])
        .rename_axis("Feature")
        .to_csv(table_path)
    )

    return table_path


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
    train_df = load_training_data(training_data, columns_to_drop=columns_to_drop)

    numeric_columns = [
        col
        for col in train_df.columns
        if col != TARGET and pd.api.types.is_numeric_dtype(train_df[col])
    ]
    categorical_columns = [
        col
        for col in train_df.columns
        if col != TARGET and not pd.api.types.is_numeric_dtype(train_df[col])
    ]

    click.echo(
        f"Training data: {train_df.shape[0]} rows, "
        f"{len(numeric_columns)} numeric and "
        f"{len(categorical_columns)} categorical features"
    )
    if columns_to_drop:
        click.echo(f"Dropped features: {columns_to_drop}")

    models = build_models(build_preprocessor(numeric_columns, categorical_columns))

    cv_results = cross_validate_models(models, train_df, seed=seed)
    table_to.mkdir(parents=True, exist_ok=True)
    cv_path = table_to / CV_FILENAME
    cv_results.to_csv(cv_path, index_label="Model")
    click.echo(f"Saved {cv_path}")
    click.echo(cv_results.round(3).to_string())

    selected_name = select_best_model(cv_results, [LOGISTIC_NAME])
    click.echo(f"Selected model: {selected_name}")

    model_path = save_models(models, selected_name, train_df, model_to)
    click.echo(f"Saved {model_path}")

    coefficients_path = save_coefficients(
        models[selected_name].fit(train_df.drop(columns=[TARGET]), train_df[TARGET]),
        table_to,
    )
    click.echo(f"Saved {coefficients_path}")


if __name__ == "__main__":
    main()