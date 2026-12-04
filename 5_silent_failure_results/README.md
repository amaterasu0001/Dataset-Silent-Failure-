# Silent failure risk prediction: cross-agent agreement + model training

**Date:** December 3, 2026 (results corrected December 4, 2026)

Train a model that predicts which patches are potential silent failures (pass the official SWE-bench
tests, fail the SWE-ABS strengthened tests), and see the results.

## Train in Google Colab

1. Open [colab.research.google.com](https://colab.research.google.com) → **File → Upload notebook** →
   `Codes/colab_train.ipynb`.
2. **Runtime → Run all**. When the first cell asks, upload `Results/train_data.csv`.
3. About one minute later you get the AUROC table, alarm metrics (accuracy, precision, recall),
   feature coefficients, and `model_risk_list.csv` (each patch's risk score from the best model) as a
   download.

## Files

| File | Contents |
|---|---|
| `Codes/colab_train.ipynb` | Colab notebook: logistic regression, random forest and gradient boosting; 5-fold CV grouped by issue; AUROC with 95% issue-bootstrap CI |
| `Codes/export_train_data.py` | Rebuilds `train_data.csv` from `3_records/` and `1_oracle1/verified.jsonl`: `python 5_silent_failure_results/Codes/export_train_data.py` |
| `Codes/agreement.py` | Agreement features, plus the full pre-planned agreement analysis (rerunning it writes its tables next to the script) |
| `Results/train_data.csv` | 1,791 orig-passing patches: agent, issue, repo, difficulty, 12 RQ2 features, 8 agreement features, label `silent_failure` (380 = 1, 1,411 = 0) |
| `Results/model_risk_list.csv` | Each patch's out-of-fold risk score from the best model (logistic regression, 12 + agreement + repo/difficulty), highest first, with the actual label |
| `Results/rates_agent.csv`, `rates_difficulty.csv`, `rates_repo.csv` | RQ2 silent failure rates (silent / orig-passing) per agent, difficulty and repository |
| `Results/silent_rate.svg` | Bar chart of the silent failure rate per agent |
| `PLAN.md` | Plan of the agreement analysis, written before its results |

## Features

- **12 RQ2 features:** patch size, files, hunks, touches tests; word overlap with the issue; trajectory
  steps, test runs, files viewed, edits.
- **8 agreement features:** how much the patch matches the other agents' patches for the same issue
  (file, location and token overlap, identical patches, size relative to peers, number of peers).

## Results (local run of the notebook)

| Feature set | Logistic regression | Random forest | Gradient boosting |
|---|---|---|---|
| 12 features | 0.700 | 0.704 | 0.672 |
| 12 + agreement | 0.711 | 0.713 | 0.699 |
| 12 + agreement + repo/difficulty | **0.728** | 0.725 | 0.705 |

AUROC, 5-fold CV grouped by issue (1,791 patches, 380 silent failures).

With an alarm on the top 46% of scores (824 of 1,791 patches), the nine models land at accuracy
59.9–63.3%, precision 29.5–33.1% and recall 63.9–71.8%.

**Best model:** logistic regression on 12 + agreement + repo/difficulty, AUROC 0.728 (95% CI 0.683–0.773).
It raises 824 alarms, 270 of which are real silent failures (554 false alarms), and misses 110 of the
380 silent failures: accuracy 62.9%, precision 32.8%, recall 71.1%.

| | Actually silent | Actually correct |
|---|---:|---:|
| Alarm (predicted silent) | 270 | 554 |
| No alarm (predicted correct) | 110 | 857 |

Calling every patch correct would give 78.8% accuracy (1,411 / 1,791) but catch no silent failure, so
accuracy alone is misleading here. The best model is picked after looking at all nine, so its 0.728 is
slightly optimistic; random forest on the same features gets 0.725, so 0.72–0.73 is the fair range.

From the pre-planned analysis (`PLAN.md`, `Codes/agreement.py`, which uses the RQ2 L2 logistic
regression, so its numbers differ slightly from the notebook's): 12 features 0.703, agreement features
alone 0.652, 12 + agreement 0.717, 12 + repo + difficulty 0.726, 12 + agreement + repo + difficulty
0.731. Adding agreement to 12 features + repo + difficulty gains only +0.006 (95% CI −0.007 to +0.017,
p = 0.33), which is not significant.

## Limits

- Labels are *potential* silent failures: the strengthened tests can themselves be wrong.
- Agreement features need several agents' patches for the same issue.
- Data covers only 5 strong agents on SWE-bench Verified (12 Python repositories).
