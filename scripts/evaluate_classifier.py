"""Evaluate the fitted classifiers on the held-out test data.

This is the script version of the "Results" section of
``reports/Student_Depression_Analysis.qmd``. It reads the test data written by
``clean_split_data.py`` and the fitted models written by ``fit_classifier.py``,
scores every model that was fitted on the test set, and saves the scores and
the confusion matrices.

Saves the accuracy, precision, recall and F1 score of each model to
``--table-to/test_results.csv``, the confusion matrix counts of each model to
``--table-to/confusion_matrix_<model>.csv``, and the confusion matrices side by
side to ``--figure-to/confusion_matrices.png``. Precision, recall and F1 all use
depression as the positive class.
"""

import pickle
from pathlib import Path

import click
import matplotlib.pyplot as plt
import pandas as pd
from sklearn.metrics import (
    ConfusionMatrixDisplay,
    accuracy_score,
    f1_score,
    precision_score,
    recall_score,
)

TARGET = "Depression"
RESULTS_FILENAME = "test_results.csv"
FIGURE_FILENAME = "confusion_matrices.png"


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
    with open(model_from, "rb") as file:
        model_bundle = pickle.load(file)

    selected_name = model_bundle["selected_model"]
    fitted_models = model_bundle["fitted_models"]
    click.echo(f"Loaded models: {', '.join(fitted_models)}")
    click.echo(f"Selected model: {selected_name}")

    test_df = pd.read_csv(test_data)
    X_test = test_df.drop(columns=[TARGET])
    y_test = test_df[TARGET]
    click.echo(f"Test data: {test_df.shape[0]} rows, {test_df.shape[1]} columns")

    test_predictions = {}
    test_rows = []

    for name, model in fitted_models.items():
        predictions = model.predict(X_test)
        test_predictions[name] = predictions

        test_rows.append(
            {
                "Model": name,
                "Accuracy": accuracy_score(y_test, predictions),
                "Precision": precision_score(y_test, predictions, zero_division=0),
                "Recall": recall_score(y_test, predictions, zero_division=0),
                "F1": f1_score(y_test, predictions, zero_division=0),
            }
        )

    test_results = pd.DataFrame(test_rows).set_index("Model")
    table_to.mkdir(parents=True, exist_ok=True)
    results_path = table_to / RESULTS_FILENAME
    test_results.to_csv(results_path, index_label="Model")
    click.echo(f"Saved {results_path}")
    click.echo(test_results.round(3).to_string())

    # A figure cannot say which axis is the true label and which is the
    # predicted one once it is out of its caption, so save the counts too.
    for name, predictions in test_predictions.items():
        table_path = table_to / f"confusion_matrix_{name.replace(' ', '_').lower()}.csv"
        (
            # a model that predicts only one class would otherwise lose the
            # other column, and the two models' tables would not line up
            pd.crosstab(
                pd.Categorical(y_test, categories=[0, 1]),
                pd.Categorical(predictions, categories=[0, 1]),
                rownames=["True label"],
                dropna=False,
            )
            .rename(columns={0: "Predicted no depression", 1: "Predicted depression"})
            .to_csv(table_path)
        )
        click.echo(f"Saved {table_path}")

    figure_to.mkdir(parents=True, exist_ok=True)
    fig, axes = plt.subplots(1, 2, figsize=(10, 4), layout="constrained")

    for ax, (name, predictions) in zip(axes, test_predictions.items()):
        ConfusionMatrixDisplay.from_predictions(
            y_test,
            predictions,
            labels=[0, 1],
            display_labels=["No depression", "Depression"],
            cmap="Blues",
            colorbar=False,
            ax=ax,
        )
        ax.set_title(name)
        ax.set_xlabel("Predicted label")
        ax.set_ylabel("Actual label")

    figure_path = figure_to / FIGURE_FILENAME
    fig.savefig(figure_path, dpi=150, bbox_inches="tight")
    plt.close(fig)
    click.echo(f"Saved {figure_path}")


if __name__ == "__main__":
    main()
