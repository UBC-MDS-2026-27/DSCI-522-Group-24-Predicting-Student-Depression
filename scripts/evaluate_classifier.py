"""Evaluate the fitted classifiers on the held-out test data.

Reads the test data and the fitted models written by ``fit_classifier.py``,
scores every model that was fitted on the test set, and saves the scores and
the confusion matrices.

Saves ``table_to/test_results.csv`` with the accuracy, precision, recall and F1
score of each model, ``table_to/confusion_matrix_<model>.csv`` for each model,
and ``figure_to/confusion_matrices.png`` with the confusion matrices side by
side. Precision, recall and F1 all use depression as the positive class.
"""

import pickle
from pathlib import Path

import click
import matplotlib.pyplot as plt
import pandas as pd
from sklearn.base import BaseEstimator
from sklearn.metrics import (
    ConfusionMatrixDisplay,
    accuracy_score,
    f1_score,
    precision_score,
    recall_score,
)

TARGET = "Depression"
DISPLAY_LABELS = ["No depression", "Depression"]
RESULTS_FILENAME = "test_results.csv"
FIGURE_FILENAME = "confusion_matrices.png"
METRICS = {
    "Accuracy": accuracy_score,
    "Precision": lambda y_true, y_pred: precision_score(
        y_true, y_pred, zero_division=0
    ),
    "Recall": lambda y_true, y_pred: recall_score(y_true, y_pred, zero_division=0),
    "F1": lambda y_true, y_pred: f1_score(y_true, y_pred, zero_division=0),
}


def load_model_bundle(model_from: Path) -> tuple[str, dict[str, BaseEstimator]]:
    """Load the selected model name and the fitted models from a pickle.

    Parameters
    ----------
    model_from : Path
        Path to the ``.pickle`` written by ``fit_classifier.py``.

    Returns
    -------
    tuple of (str, dict)
        The name of the selected model, and the fitted models keyed by name.

    Raises
    ------
    click.ClickException
        If the file is missing or does not hold what ``fit_classifier.py``
        wrote.
    """
    if not model_from.is_file():
        raise click.ClickException(
            f"Fitted model not found at '{model_from}'. "
            "Run scripts/fit_classifier.py first."
        )

    with open(model_from, "rb") as file:
        bundle = pickle.load(file)

    if not isinstance(bundle, dict):
        raise click.ClickException(
            f"'{model_from}' does not look like a model bundle. Re-run "
            "scripts/fit_classifier.py to write it again."
        )

    missing = {"selected_model", "fitted_models"} - set(bundle)
    if missing:
        raise click.ClickException(
            f"'{model_from}' is missing {', '.join(sorted(missing))}. Re-run "
            "scripts/fit_classifier.py to write it again."
        )

    return bundle["selected_model"], bundle["fitted_models"]


def load_test_data(
    test_data: Path,
    fitted_models: dict[str, BaseEstimator],
    target: str = TARGET,
) -> pd.DataFrame:
    """Load the test data and check it matches the features the models saw.

    Parameters
    ----------
    test_data : Path
        Path to the test data ``.csv`` written by ``clean_split_data.py``.
    fitted_models : dict
        The fitted models, used to check the feature columns.
    target : str, optional
        Name of the target column, by default ``"Depression"``.

    Returns
    -------
    pandas.DataFrame
        The test data.

    Raises
    ------
    click.ClickException
        If the file is missing, the target column is absent, or the features do
        not match the ones the models were fitted with.
    """
    if not test_data.is_file():
        raise click.ClickException(
            f"Test data not found at '{test_data}'. "
            "Run scripts/clean_split_data.py first."
        )

    test_df = pd.read_csv(test_data)

    if target not in test_df.columns:
        raise click.ClickException(
            f"Column '{target}' not found in '{test_data}'. "
            f"Found columns: {', '.join(map(str, test_df.columns))}."
        )

    features = test_df.drop(columns=[target]).columns
    for name, model in fitted_models.items():
        if hasattr(model, "feature_names_in_"):
            expected = list(model.feature_names_in_)
            if list(features) != expected:
                raise click.ClickException(
                    f"The features in '{test_data}' do not match the ones '{name}' "
                    "was fitted with. Re-run scripts/fit_classifier.py on the "
                    "training data from the same split."
                )

    return test_df


def evaluate_models(
    fitted_models: dict[str, BaseEstimator],
    test_df: pd.DataFrame,
    target: str = TARGET,
) -> tuple[pd.DataFrame, dict[str, pd.Series]]:
    """Score every fitted model on the test data.

    Parameters
    ----------
    fitted_models : dict
        The fitted models keyed by name.
    test_df : pandas.DataFrame
        The test data.
    target : str, optional
        Name of the target column, by default ``"Depression"``.

    Returns
    -------
    tuple of (pandas.DataFrame, dict)
        The scores, one row per model and one column per metric, and the
        predictions of each model keyed by name.
    """
    features = test_df.drop(columns=[target])
    labels = test_df[target]

    rows = []
    predictions = {}
    for name, model in fitted_models.items():
        predicted = pd.Series(model.predict(features))
        predictions[name] = predicted
        rows.append(
            {
                "Model": name,
                **{
                    metric: score(labels, predicted)
                    for metric, score in METRICS.items()
                },
            }
        )

    return pd.DataFrame(rows).set_index("Model"), predictions


def save_test_results(test_results: pd.DataFrame, table_to: Path) -> Path:
    """Save the test scores to a ``.csv``.

    Parameters
    ----------
    test_results : pandas.DataFrame
        The scores from :func:`evaluate_models`.
    table_to : Path
        Folder to save the table in. Created if it does not exist.

    Returns
    -------
    Path
        Path of the saved table.
    """
    table_to.mkdir(parents=True, exist_ok=True)

    table_path = table_to / RESULTS_FILENAME
    test_results.to_csv(table_path, index_label="Model")
    return table_path


def save_confusion_matrix_tables(
    predictions: dict[str, pd.Series],
    test_df: pd.DataFrame,
    table_to: Path,
    target: str = TARGET,
) -> list[Path]:
    """Save one confusion matrix ``.csv`` per model.

    A figure cannot say which axis is the true label and which is the predicted
    one once it is out of its caption, so the counts are saved as tables too.

    Parameters
    ----------
    predictions : dict
        The predictions of each model keyed by name.
    test_df : pandas.DataFrame
        The test data.
    table_to : Path
        Folder to save the tables in. Created if it does not exist.
    target : str, optional
        Name of the target column, by default ``"Depression"``.

    Returns
    -------
    list of Path
        Paths of the saved tables, in the order of ``predictions``.
    """
    table_to.mkdir(parents=True, exist_ok=True)

    paths = []
    for name, predicted in predictions.items():
        table_path = table_to / f"confusion_matrix_{name.replace(' ', '_').lower()}.csv"
        (
            # a model that predicts only one class would otherwise lose the
            # other column, and the two models' tables would not line up
            pd.crosstab(
                pd.Categorical(test_df[target], categories=[0, 1]),
                pd.Categorical(predicted, categories=[0, 1]),
                rownames=["True label"],
                dropna=False,
            )
            .rename(columns={0: "Predicted no depression", 1: "Predicted depression"})
            .to_csv(table_path)
        )
        paths.append(table_path)

    return paths


def save_confusion_matrix_figure(
    predictions: dict[str, pd.Series],
    test_df: pd.DataFrame,
    figure_to: Path,
    target: str = TARGET,
) -> Path:
    """Save the confusion matrices of every model in one figure.

    Parameters
    ----------
    predictions : dict
        The predictions of each model keyed by name.
    test_df : pandas.DataFrame
        The test data.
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

    figure, axes = plt.subplots(
        1, len(predictions), figsize=(10, 4), layout="constrained"
    )

    for axes_i, (name, predicted) in zip(axes, predictions.items()):
        ConfusionMatrixDisplay.from_predictions(
            test_df[target],
            predicted,
            labels=[0, 1],
            display_labels=DISPLAY_LABELS,
            cmap="Blues",
            colorbar=False,
            ax=axes_i,
        )
        axes_i.set_title(name)
        axes_i.set_xlabel("Predicted label")
        axes_i.set_ylabel("Actual label")

    figure_path = figure_to / FIGURE_FILENAME
    figure.savefig(figure_path, dpi=150, bbox_inches="tight")
    plt.close(figure)
    return figure_path


@click.command()
@click.option(
    "--test-data",
    type=click.Path(exists=True, dir_okay=False, path_type=Path),
    required=True,
    help="Path to the test data (.csv) written by clean_split_data.py.",
)
@click.option(
    "--model-from",
    type=click.Path(exists=True, dir_okay=False, path_type=Path),
    required=True,
    help="Path to the fitted model (.pickle) written by fit_classifier.py.",
)
@click.option(
    "--figure-to",
    type=click.Path(file_okay=False, path_type=Path),
    required=True,
    help="Folder to save the figure in (created if it doesn't exist).",
)
@click.option(
    "--table-to",
    type=click.Path(file_okay=False, path_type=Path),
    required=True,
    help="Folder to save the tables in (created if it doesn't exist).",
)
def main(test_data: Path, model_from: Path, figure_to: Path, table_to: Path) -> None:
    """Evaluate the fitted models on the test data and save the results."""
    selected_name, fitted_models = load_model_bundle(model_from)
    click.echo(f"Loaded models: {', '.join(fitted_models)}")
    click.echo(f"Selected model: {selected_name}")

    test_df = load_test_data(test_data, fitted_models)
    click.echo(f"Test data: {test_df.shape[0]} rows, {test_df.shape[1]} columns")

    test_results, predictions = evaluate_models(fitted_models, test_df)
    table_path = save_test_results(test_results, table_to)
    click.echo(f"Saved {table_path}")
    click.echo(test_results.round(3).to_string())

    for path in save_confusion_matrix_tables(predictions, test_df, table_to):
        click.echo(f"Saved {path}")

    figure_path = save_confusion_matrix_figure(predictions, test_df, figure_to)
    click.echo(f"Saved {figure_path}")


if __name__ == "__main__":
    main()