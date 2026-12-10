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

## Fixed - 2026-12-09 by Isaac Wuu
- **TA, Milestone 2:** The README lacked clear instructions on preparing raw data, processing it, and running the analysis in the container with exact commands. Replaced the manual script list with a clear description of each pipeline stage and designated data/output folders, plus exact `docker compose run --rm analysis-env` commands (`make all`, `make clean`, and `pytest`). ([#PR_NUMBER](https://github.com/UBC-MDS-2026-27/DSCI-522-Group-24-Predicting-Student-Depression/pull/PR_NUMBER))
