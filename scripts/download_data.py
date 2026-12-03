"""Download the raw Student Depression dataset into the project's raw data folder.

The dataset is published on Kaggle, so this script uses kagglehub to download
(and cache) it, then copies its CSV to a fixed, descriptive path that the next
script reads. Re-running the script is safe: if the CSV is already present it
is left alone unless --force is given.
"""

import shutil
from pathlib import Path

import click
import kagglehub

DATASET = "mkhoirulmustaqim/student-depression-detection-dataset"
FILENAME = "Student_Depression_Dataset.csv"


def download_dataset(dataset: str, write_to: Path, force: bool = False) -> Path:
    """Download a Kaggle dataset and copy its CSV into a folder of raw data.

    kagglehub stores the downloaded files in its own cache and returns the
    path of that cache directory. This function copies the single CSV it
    finds from there to a fixed filename, so the rest of the pipeline does
    not depend on the cache location.

    Args:
        dataset: Kaggle dataset slug in "owner/dataset-name" form.
        write_to: Folder that receives the raw CSV. It is created if it does
            not exist.
        force: Download and copy again even if the target CSV already exists.
            Defaults to False, so a normal re-run does nothing and works
            without an internet connection.

    Returns:
        The path of the copied raw CSV, write_to / FILENAME.

    Raises:
        click.ClickException: If the download fails (for example, no internet
            connection or a wrong dataset slug) or if the downloaded folder
            does not contain exactly one CSV file.
    """
    destination = write_to / FILENAME
    if destination.exists() and not force:
        click.echo(f"{destination} already exists; skipping the download.")
        return destination

    try:
        download_dir = Path(kagglehub.dataset_download(dataset))
    except Exception as error:  # kagglehub raises several exception types
        raise click.ClickException(
            f"Could not download the Kaggle dataset {dataset!r}: {error}\n"
            "Check your internet connection and the dataset slug. If the "
            "dataset needs credentials, run `kagglehub.login()` first or set "
            "KAGGLE_USERNAME and KAGGLE_KEY."
        ) from error

    csv_files = sorted(download_dir.rglob("*.csv"))
    if not csv_files:
        raise click.ClickException(
            f"No CSV file was found in the downloaded dataset {download_dir}."
        )
    if len(csv_files) > 1:
        names = "\n".join(str(path.relative_to(download_dir)) for path in csv_files)
        raise click.ClickException(
            "The downloaded dataset contains more than one CSV file, so it is "
            f"not clear which one is the student data:\n{names}"
        )

    write_to.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(csv_files[0], destination)
    click.echo(f"Copied {csv_files[0].name} to {destination}.")
    return destination


@click.command()
@click.option(
    "--dataset",
    default=DATASET,
    show_default=True,
    help="Kaggle dataset slug in 'owner/dataset-name' form.",
)
@click.option(
    "--write-to",
    type=click.Path(file_okay=False, path_type=Path),
    required=True,
    help="Folder to save the raw CSV in (created if it doesn't exist).",
)
@click.option(
    "--force",
    is_flag=True,
    help="Download and copy the CSV again even if it already exists.",
)
def main(dataset: str, write_to: Path, force: bool) -> None:
    """Download the student depression dataset and copy its CSV to --write-to."""
    download_dataset(dataset, write_to, force=force)


if __name__ == "__main__":
    main()