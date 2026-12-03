# Silent failure risk prediction: cross-agent agreement + model training

**Date:** December 3, 2026

Train a model that predicts which patches are potential silent failures (pass the official SWE-bench
tests, fail the SWE-ABS strengthened tests), and see the results.

## Train in Google Colab

1. Open [colab.research.google.com](https://colab.research.google.com) → **File → Upload notebook** →
   `colab_train.ipynb`.
2. **Runtime → Run all**. When the first cell asks, upload `train_data.csv`.
3. About one minute later you get the AUROC table, alarm metrics (accuracy, precision, recall),
   feature coefficients, and `model_risk_list.csv` (each patch's risk score from the best model) as a
   download.

## Files

| File | Contents |
|---|---|
| `colab_train.ipynb` | Colab notebook: logistic regression, random forest and gradient boosting; 5-fold CV grouped by issue; AUROC with 95% issue-bootstrap CI |
| `train_data.csv` | 1,791 orig-passing patches: agent, issue, repo, difficulty, 12 RQ2 features, 8 agreement features, label `silent_failure` (380 = 1) |
| `export_train_data.py` | Rebuilds `train_data.csv` from `3_records/` and `1_oracle1/verified.jsonl`: `python 5_silent_failure_results/export_train_data.py` |
| `model_risk_list.csv` | Each patch's out-of-fold risk score from the best model (random forest), highest first, with the actual label |
| `agreement.py` | Agreement features, plus the full pre-planned agreement analysis (rerunning it writes its tables into this folder) |
| `PLAN.md` | Plan of the agreement analysis, written before its results |

## Features

- **12 RQ2 features:** patch size, files, hunks, touches tests; word overlap with the issue; trajectory
  steps, test runs, files viewed, edits.
- **8 agreement features:** how much the patch matches the other agents' patches for the same issue
  (file, location and token overlap, identical patches, size relative to peers, number of peers).

## Results (local run of the notebook)

| Feature set | Logistic regression | Random forest | Gradient boosting |
|---|---|---|---|
| 12 features | 0.703 | 0.714 | 0.688 |
| 12 + agreement | 0.714 | 0.722 | 0.712 |
| 12 + agreement + repo/difficulty | 0.731 | 0.741 | 0.724 |

AUROC, 5-fold CV grouped by issue. With an alarm on the top 46% of scores, every model lands at
accuracy 62–64%, precision 32–33%, recall 69–72% (best: random forest, 63.5% / 33.4% / 72.4%).
Calling every patch correct would give 78.8% accuracy but catch no silent failure, so accuracy alone
is misleading here. The best model is picked after looking at all nine, so its 0.741 is
slightly optimistic; 0.72–0.74 is the fair range.

From the pre-planned analysis (`PLAN.md`): agreement features alone reach 0.652, but adding them to
12 features + repo + difficulty gains only +0.006 (95% CI −0.007 to +0.017), which is not significant.

## Limits

- Labels are *potential* silent failures: the strengthened tests can themselves be wrong.
- Agreement features need several agents' patches for the same issue.
- Data covers only 5 strong agents on SWE-bench Verified (12 Python repositories).
