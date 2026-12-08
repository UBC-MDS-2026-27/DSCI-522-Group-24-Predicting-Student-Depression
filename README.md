# Predicting Student Depression

**Authors:** Isaac Wu, Quinn Scheider, Ankit Chhikara, and Shrey Mudgal

Course project for DSCI 522 (Reproducible and Trustworthy Data Science Workflows) in the Master of Data Science program at the University of British Columbia.

## About

This project explores student depression using the [Student Depression Detection Dataset](https://www.kaggle.com/datasets/mkhoirulmustaqim/student-depression-detection-dataset). It contains 4,464 student records, 12 predictor variables covering demographic, socioeconomic, academic, relationship, and health information, and a binary `Depression` outcome (`Yes` or `No`).

**Research question:** To what extent can demographic, socioeconomic, academic, and self-reported well-being features predict the depression label recorded in this survey dataset? We investigate this by exploring the data and comparing logistic regression with a majority-class baseline, using an 80/20 stratified train-test split (random seed 42) and five-fold stratified cross-validation on the training data. Our goal is to evaluate prediction of the dataset's labels and examine associated features, not to diagnose depression.

On the held-out test set, logistic regression achieved an accuracy of 0.971, precision of 0.961, recall of 0.929, and F1 score of 0.945. The majority-class baseline achieved an accuracy of 0.731. These results apply to this dataset and split and do not establish that the model generalizes to other student populations.

**Limitations:** Health-condition categories are strongly associated with the depression labels in this dataset and may inflate model performance. This possible source of target leakage warrants further investigation. This model is for an academic project only and must not be used to diagnose depression or make decisions about an individual's care.

## Report

Read the [published HTML report](https://ubc-mds-2026-27.github.io/DSCI-522-Group-24-Predicting-Student-Depression/) or open the [PDF report](reports/Student_Depression_Analysis.pdf). The editable [Quarto source](reports/Student_Depression_Analysis.qmd) is also available.

## Usage

We run the analysis in a Docker container so that users share the same software and package versions. The image is published on [Docker Hub](https://hub.docker.com/r/qscheide/dsci-522-group-24-predicting-student-depression).

### Setup

Install and launch [Docker](https://www.docker.com/get-started/), then clone this repository and move into its root directory:

```bash
git clone https://github.com/UBC-MDS-2026-27/DSCI-522-Group-24-Predicting-Student-Depression.git
cd DSCI-522-Group-24-Predicting-Student-Depression
```

If you do not already have an Ed25519 SSH key, make one before running Docker Compose. Press Enter at each prompt to accept the defaults:

```bash
ssh-keygen -t ed25519
```

Without this key, Docker may create a folder named `~/.ssh/id_ed25519.pub`, and SSH access to the container will fail. If that happens, stop Compose and confirm that this path is an accidentally created empty folder, not a key file. Remove the folder with `rmdir ~/.ssh/id_ed25519.pub` on macOS/Linux or `Remove-Item "$HOME\.ssh\id_ed25519.pub"` in PowerShell, then create the key and retry.

Download the project image:

```bash
docker compose pull
```

Run the following commands from the repository root. Each
`docker compose run --rm` command starts a temporary container with the project
environment and removes it when the command finishes.

#### 1. Download the raw data

The script saves the CSV to `data/raw/Student_Depression_Dataset.csv`. It
downloads the public Kaggle dataset with `kagglehub` if the file is not already
present; downloading requires an internet connection.

```bash
docker compose run --rm analysis-env uv run python scripts/download_data.py \
  --write-to data/raw
```

#### 2. Validate and split the data

This script runs the data validation checks, then creates the stratified
training and test files in `data/processed/`. The `--seed` option makes the
split reproducible.

```bash
docker compose run --rm analysis-env uv run python scripts/validate_split_data.py \
  --raw-data data/raw/Student_Depression_Dataset.csv \
  --data-to data/processed \
  --seed 42
```

`clean_split_data.py` is an alternative that creates the same training and test
files without the validation checks. Do not run both split scripts in the
pipeline, because each writes the same output files. To use the alternative,
run:

```bash
docker compose run --rm analysis-env uv run python scripts/clean_split_data.py \
  --raw-data data/raw/Student_Depression_Dataset.csv \
  --data-to data/processed \
  --seed 42
```

#### 3. Generate exploratory figures and tables

The EDA script reads only the training data and saves its figures and tables
under `results/`.

```bash
docker compose run --rm analysis-env uv run python scripts/eda.py \
  --training-data data/processed/depression_train.csv \
  --figure-to results/figures \
  --table-to results/tables
```

#### 4. Fit and compare the classifiers

The fitting script runs five-fold cross-validation on the training data, then
saves the fitted models and model tables.

```bash
docker compose run --rm analysis-env uv run python scripts/fit_classifier.py \
  --training-data data/processed/depression_train.csv \
  --model-to results/models \
  --table-to results/tables \
  --seed 42
```

#### 5. Evaluate on the held-out test data

The evaluation script reads the test split and fitted models, then saves the
test metrics, confusion-matrix tables, and figure.

```bash
docker compose run --rm analysis-env uv run python scripts/evaluate_classifier.py \
  --test-data data/processed/depression_test.csv \
  --model-from results/models/depression_classifier.pickle \
  --figure-to results/figures \
  --table-to results/tables
```

#### 6. Render and publish the report

The report reads the figures and tables generated above. The repository's
[`_quarto.yml`](_quarto.yml) already includes `reports/*.qmd`, so no report path
is needed:

```bash
docker compose run --rm analysis-env uv run quarto render
```

Quarto writes the HTML and PDF reports next to their source in `reports/`. The
HTML is self-contained. Copy it to `docs/index.html` to update the version
published on GitHub Pages:

```bash
cp reports/Student_Depression_Analysis.html docs/index.html
```

In PowerShell, use:

```powershell
Copy-Item reports/Student_Depression_Analysis.html docs/index.html
```

## Tests

The functions in [`src/`](src) are unit tested in [`tests/`](tests) with [pytest](https://docs.pytest.org/). Run the tests from the repository root with `python -m`, so that Python can find the `src` package:

```bash
docker compose run --rm analysis-env uv run python -m pytest
```

If you use plain `uv run pytest` and you get `ModuleNotFoundError: No module named 'src'`, it is because it does not add the repository root to Python's path.

## Contributing

See [`CONTRIBUTING.md`](CONTRIBUTING.md) for setup and instructions on changing the analysis.

## Dependencies

Docker with Docker Compose is required. The container includes Quarto and the Python version selected by [`.python-version`](.python-version); Python packages, including [pytest](https://docs.pytest.org/) for the unit tests, are specified in [`pyproject.toml`](pyproject.toml) and locked in [`uv.lock`](uv.lock). You do not need to install Python, uv, or Quarto on your computer.

## AI use

We used [ChatGPT](https://chatgpt.com/) GPT-6 to resolve Git-related merge conflicts, explain error messages and other code-related issues, and assist with writing and debugging code for our analysis. We used [DeepSeek](https://www.deepseek.com/en/) 4.1 Flash to draft and revise the repository documentation, specifically [`CONTRIBUTING.md`](CONTRIBUTING.md) and [`LICENSE.md`](LICENSE.md); DeepSeek was not used in the data analysis. In addition, we used Gemini for checking grammars and documentations. All AI-generated changes were reviewed, tested, and edited by the authors, who take full responsibility for the content of this repository.

Example prompts:

- “Are there any remaining issues with the YAML header, Python setup chunk, or citations?”
- “What does `git pull --ff-only` do, and when should I use it?”
- “I have started my work, i already created a branch locally and i have edited the code of conduct .md file. However, i did a merging on the comment regarding the report. Do i need to pull again since there might be changes when i want to push, What do you advice just to avoid merge conflicts.”
- “Instead of me saying almost always 3, can i use proportion, then the 2 charts in the middle of my plot is shifted, anything wrong with my code?”

## License

The analysis report is licensed under [CC BY-NC-ND 4.0](https://creativecommons.org/licenses/by-nc-nd/4.0/), and the software code is licensed under the [MIT License](LICENSE.md). See [`LICENSE.md`](LICENSE.md) for the full terms.

## References

- mkhoirulmustaqim. (n.d.). *Student Depression Detection Dataset* [Data set]. Kaggle. [Dataset page](https://www.kaggle.com/datasets/mkhoirulmustaqim/student-depression-detection-dataset).
- Additional research, software, and AI references are listed in the [analysis report](reports/Student_Depression_Analysis.html).