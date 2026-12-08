"""Download the raw Student Depression dataset into the project's raw data folder.

The dataset is published on Kaggle, so this script uses kagglehub to download
(and cache) it, then copies its CSV to a fixed, descriptive path that the next
script reads. kagglehub caches the download, so re-running after the CSV is
already present downloads nothing new.
"""

import shutil
from pathlib import Path

import click
import kagglehub

DATASET = "mkhoirulmustaqim/student-depression-detection-dataset"
FILENAME = "Student_Depression_Dataset.csv"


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
def main(dataset: str, write_to: Path) -> None:
    """Download the student depression dataset and copy its CSV to --write-to."""
    write_to.mkdir(parents=True, exist_ok=True)
    raw_path = write_to / FILENAME

    if not raw_path.exists():
        # kagglehub downloads the latest version of the dataset to its own
        # cache and returns the path of that folder
        download_dir = Path(kagglehub.dataset_download(dataset))

        # find the CSV in the cache and copy it to the raw data folder
        csv_files = sorted(download_dir.rglob("*.csv"))
        if not csv_files:
            raise click.ClickException(
                f"No CSV file was found in the downloaded dataset {download_dir}."
            )
        shutil.copy(csv_files[0], raw_path)

    click.echo(f"Raw data: {raw_path}")


if __name__ == "__main__":
    main()
