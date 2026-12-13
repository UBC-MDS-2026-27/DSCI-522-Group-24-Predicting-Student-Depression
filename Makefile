# Makefile for the Predicting Student Depression analysis.
#
# Run every command from the repository root inside the Docker container:
#   docker compose run --rm analysis-env make all    # run the whole analysis
#   docker compose run --rm analysis-env make clean  # delete everything it made
#
# The rules with several outputs use grouped targets (&:), which need GNU make
# 4.3 or later, as installed in the container.
#
# Each step lists the data and script it reads, so make reruns only the steps
# whose inputs have changed since the last run.

RAW_DATA = data/raw/Student_Depression_Dataset.csv
TRAIN_DATA = data/processed/depression_train.csv
TEST_DATA = data/processed/depression_test.csv
CLEAN_DATA = data/processed/student_depression_clean.csv
MODEL = results/models/depression_classifier.pickle
REPORT = reports/Student_Depression_Analysis

EDA_FIGURES = results/figures/target_distribution.png \
	results/figures/numeric_distribution.png \
	results/figures/categorical_distribution.png
EDA_TABLES = results/tables/describe_numeric_train.csv \
	results/tables/describe_categorical_train.csv
FIT_TABLES = results/tables/cv_results.csv \
	results/tables/coefficients.csv
EVAL_TABLES = results/tables/test_results.csv \
	results/tables/confusion_matrix_logistic_regression.csv \
	results/tables/confusion_matrix_majority-class_baseline.csv
EVAL_FIGURES = results/figures/confusion_matrices.png

.PHONY: all publish clean test

# run the whole analysis, from downloading the data to publishing the report
all: publish $(REPORT).pdf

# copy the rendered HTML report to docs/ for GitHub Pages
publish: docs/index.html

# run the unit tests of the functions in src/
test:
	uv run python -m pytest tests/

# download the raw data from Kaggle
$(RAW_DATA): scripts/download_data.py
	uv run python scripts/download_data.py --write-to data/raw

# validate the raw data, save the cleaned data and the 80/20 train/test split
$(TRAIN_DATA) $(TEST_DATA) $(CLEAN_DATA) &: $(RAW_DATA) scripts/validate_split_data.py scripts/clean_split_data.py src/validate_target_prevalence.py
	uv run python scripts/validate_split_data.py --raw-data $(RAW_DATA) --data-to data/processed --seed 42

# explore the training data and save its figures and summary tables
$(EDA_FIGURES) $(EDA_TABLES) &: $(TRAIN_DATA) scripts/eda.py src/plot_categorical_distributions.py
	uv run python scripts/eda.py --training-data $(TRAIN_DATA) --figure-to results/figures --table-to results/tables

# fit and cross-validate the classifiers, save the models, CV scores and coefficients
$(MODEL) $(FIT_TABLES) &: $(TRAIN_DATA) scripts/fit_classifier.py src/split_feature_columns.py
	uv run python scripts/fit_classifier.py --training-data $(TRAIN_DATA) --model-to results/models --table-to results/tables --seed 42

# score the fitted classifiers on the test data, save the scores and confusion matrices
$(EVAL_TABLES) $(EVAL_FIGURES) &: $(TEST_DATA) $(MODEL) scripts/evaluate_classifier.py src/make_confusion_table.py
	uv run python scripts/evaluate_classifier.py --test-data $(TEST_DATA) --model-from $(MODEL) --figure-to results/figures --table-to results/tables

# render the HTML report from the Quarto source and every result it shows
$(REPORT).html: $(REPORT).qmd reports/references.bib _quarto.yml $(CLEAN_DATA) $(TRAIN_DATA) $(TEST_DATA) \
		$(EDA_FIGURES) $(EDA_TABLES) $(FIT_TABLES) $(EVAL_TABLES) $(EVAL_FIGURES)
	uv run quarto render $(REPORT).qmd --to html

# render the PDF version of the report from the same inputs
$(REPORT).pdf: $(REPORT).qmd reports/references.bib _quarto.yml $(CLEAN_DATA) $(TRAIN_DATA) $(TEST_DATA) \
		$(EDA_FIGURES) $(EDA_TABLES) $(FIT_TABLES) $(EVAL_TABLES) $(EVAL_FIGURES)
	uv run quarto render $(REPORT).qmd --to typst

# publish the HTML report to docs/ for GitHub Pages
docs/index.html: $(REPORT).html
	mkdir -p docs
	cp $(REPORT).html docs/index.html
	touch docs/.nojekyll

# delete everything the pipeline made, but keep docs/ for GitHub Pages
clean:
	rm -rf data/raw data/processed
	rm -rf results/figures results/tables results/models
	rm -rf $(REPORT).html $(REPORT).pdf $(REPORT)_files
	rm -rf .quarto .pytest_cache __pycache__ scripts/__pycache__ src/__pycache__ tests/__pycache__
	rm -f reports/*.quarto_ipynb
