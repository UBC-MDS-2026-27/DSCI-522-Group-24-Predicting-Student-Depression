# Changelog

## Fixed - 2026-12-09 by Shrey Mudgal

- **Peer review (Eshadhi, Milestone 3), point 1:** The report listed the four authors
  but gave no affiliation. Added an `affiliations:` block to the YAML front matter so
  every author now carries "UBC MDS (2026–2027)" in both the HTML and PDF renders.
  Verified each affiliation line fits its author column without wrapping or overlap. ([#2](https://github.com/UBC-MDS-2026-27/data-analysis-review-2026/issues/2#issuecomment-7546146491) [report lines 3–15](https://github.com/UBC-MDS-2026-27/DSCI-522-Group-24/blob/fix-peer-review-and-milestone-1/reports/Student_Depression_Analysis.qmd#L3-L15)) https://github.com/UBC-MDS-2026-27/DSCI-522-Group-24-Predicting-Student-Depression/pull/78

- **TA, Milestone 1, rubric 5.1 (`-0.25`):** "no explanation about limitations of
  this analyses." The Summary ended on the model's strengths with no mention of what
  the result does not establish. Added a closing "Two caveats temper these results"
  paragraph naming the two substantive limits: the health-condition feature is nearly
  deterministic of the label in this sample, and the test set came from the same
  single-institution survey as the training set. https://github.com/UBC-MDS-2026-27/DSCI-522-Group-24-Predicting-Student-Depression/pull/78

- **TA, Milestone 1, rubric 5.2 (`-0.25`):** "please don't use variables name
  (variable_name) seperated by underscore in writing papers… should be written such as
  'Living style', 'Cost without study'." Rewrote every underscored variable name in
  prose as a spaced phrase: `Home division`, `Family background`, `Living style`,
  `Cost without study`, `Current semester`, `Relationship status`, `Marital status`,
  `Friend circle`, `Health condition`. https://github.com/UBC-MDS-2026-27/DSCI-522-Group-24-Predicting-Student-Depression/pull/78

- **TA, Milestone 1, rubric 5.5 (`-0.5`):** "In addition to the findings about testing
  the model, one of key questions is to find what variables are correlated with student
  depression. Discussion misses this and only explains about the model testing." Added a
  new `## Which Variables Correlate with Student Depression` subsection that walks
  through the coefficient table by magnitude.
  Also added a closing paragraph to `## Limitations and implications` that links those
  limits back to the research question. https://github.com/UBC-MDS-2026-27/DSCI-522-Group-24-Predicting-Student-Depression/pull/78

- ## Fixed by Quinn Scheider

- **Peer review (@grahamgreene88), point 3.** The report used mean validation F1 to support a claim about stability across folds. Updated the Model Training section to report mean F1 for the baseline comparison and the fold standard deviation for variability. [Peer review](https://github.com/UBC-MDS-2026-27/data-analysis-review-2026/issues/2#issuecomment-7613172507) · [Report source](reports/Student_Depression_Analysis.qmd#L159)

## Fixed - 2026-12-10 by Ankit Chhikara

- **Peer review (grahamgreene88, Milestone 3), point 2:** "Tables 2, 4, 5 and 6 have
  unrounded float values that have many extra decimal places." The report now rounds
  the numerical summary and the coefficients to 2 decimals, and the cross-validation
  and test scores to 3 decimals, the same precision the text uses. The CSV files in
  `results/tables/` keep full precision, so no calculation is affected.
  ([Peer review](https://github.com/UBC-MDS-2026-27/data-analysis-review-2026/issues/2#issuecomment-7613172507),
  [report source](reports/Student_Depression_Analysis.qmd))

- **Peer review (Nei112, Milestone 3), point 3:** "The report source reads
  student_depression_clean.csv, but both splitting scripts only save the training and
  test CSVs... If it is deleted or the raw data changes, the report could fail or use
  an outdated file." `scripts/validate_split_data.py` now saves the validated, encoded
  dataset to `data/processed/student_depression_clean.csv` in the same step that writes
  the training and test splits, and the new `Makefile` lists it as an input of the
  report, so `make clean` followed by `make all` regenerates it from the raw data.
  ([#2](https://github.com/UBC-MDS-2026-27/data-analysis-review-2026/issues/2),
  [validate_split_data.py](scripts/validate_split_data.py), [Makefile](Makefile))

- **Peer review (Nei112, Milestone 3), point 1:** "The GitHub Pages link currently shows
  the Quarto source, including the YAML header and Python code, instead of a formatted
  report." `docs/index.html` held a copy of the `.qmd` file. The `publish` target of the
  new `Makefile` renders the report and copies the rendered HTML to `docs/index.html`
  (with `docs/.nojekyll`), and `docs/index.html` is now the rendered report with its
  figures, tables and computed values.
  ([#2](https://github.com/UBC-MDS-2026-27/data-analysis-review-2026/issues/2),
  [Makefile](Makefile), [docs/index.html](docs/index.html))

- **Peer review (NexoDu, Milestone 3), point 3:** "the reported odds ratios don't
  directly compare the 'Good' and 'Critical' categories for the students. I would
  suggest calculating the odds ratio using the difference between the two
  coefficients." The report now gives one odds ratio for "Critical" against "Good"
  health, calculated from the difference between the two coefficients, in place of two
  separate odds ratios. It also explains why the ratio is so extreme.
  ([Peer review](https://github.com/UBC-MDS-2026-27/data-analysis-review-2026/issues/2#issuecomment-7609363606),
  [report source](reports/Student_Depression_Analysis.qmd))

## Fixed - 2026-12-09 by Isaac Wuu
- **TA, Milestone 2:** The README lacked clear instructions on preparing raw data, processing it, and running the analysis in the container with exact commands. Replaced the manual script list with a clear description of each pipeline stage and designated data/output folders, plus exact `docker compose run --rm analysis-env` commands (`make all`, `make clean`, and `pytest`). ([#83](https://github.com/UBC-MDS-2026-27/DSCI-522-Group-24-Predicting-Student-Depression/pull/83))

## Fixed - 2026-12-13 by Isaac Wu

- **Peer review (NexoDu, point 4):** The numeric summary table did not explain
  `Cost_without_study` or identify its measurement units. Added a note beside the
  table explaining our interpretation as reported costs excluding study-related
  expenses and clarifying that the source does not specify expense coverage,
  currency, or reporting period. ([Peer review](https://github.com/UBC-MDS-2026-27/data-analysis-review-2026/issues/2#issuecomment-7609363606),
  [report source](reports/Student_Depression_Analysis.qmd#L138))
