# Oracle 1, Oracle 2, and All Derived Files

**Date:** November 30, 2026

This directory contains copies of all files related to **Oracle 1, Oracle 2, and the datasets and analysis results derived from them**.

All files are organized into six main directories to make the experimental data, agent outputs, evaluation results, and research artifacts easier to navigate.

**Important:** These are copies of the original files. The original files remain unchanged in their respective source directories: `keel_01/data/`, `results/`, and `release/`.

## 1. Directory Structure

| Directory | Contents | Original Source |
|---|---|---|
| `1_oracle1/` | SWE-bench Verified dataset containing 500 bug instances, including issues, gold patches, and test information | `results/verified.jsonl` |
| `1_oracle1/submissions/<agent>/` | Agent-specific results, metadata, patch files, reports, and execution trajectories | `data/submissions/` |
| `2_oracle2/` | SWE-ABS evaluation verdicts for 39 agents across 500 instances | `data/sweabs/` |
| `2_oracle2/per_agent/` | Individual JSON and CSV files containing Oracle 2 results for our five selected agents (500 records per agent) | `data/sweabs/per_agent/` |
| `3_records/` | Keel-generated records containing Oracle 1 and Oracle 2 labels, 14 extracted features, and patch diffs | `results/agents/` |
| `4_dataset/` | Final dataset files, including `patches.jsonl`, `agents.csv`, documentation, license, and patch-fetching script | `release/silent-failures-v1/` |
| `5_silent_failure_results/` | RQ2 rates (three CSV files, one SVG) and silent failure risk prediction: training data (12 RQ2 + 8 cross-agent agreement features), a Google Colab training notebook, per-patch risk scores, and the agreement analysis plan and script | `results/rq2/`, new (December 2026) |
| `6_notes/` | Source documentation, download logs, checksums, dataset statistics, discrepancies, and the Gap 2 analysis plan | `data/`, `docs/` |

## 2. Detailed Directory Contents

### 1. Oracle 1 — Original Test Evaluation

**Directory:** `1_oracle1/`

- `verified.jsonl` — The SWE-bench Verified dataset containing 500 bug instances, their problem descriptions, reference patches, and test information.
- `submissions/<agent>/` — Contains the execution outputs for each of the five selected agents:
  - `results/results.json` — Oracle 1 evaluation results (not available for mini-SWE-agent).
  - `metadata.yaml` — Agent execution metadata.
  - `logs/<bug>/patch.diff` — Generated patch for each bug instance.
  - `logs/<bug>/report.json` — Execution and evaluation reports.
  - `trajs/` — Agent execution trajectories and reasoning/action logs.

**Total submission size:** Approximately 1.3 GB.

### 2. Oracle 2 — SWE-ABS Evaluation

**Directory:** `2_oracle2/`

- `swe_abs_per_instance_verdicts.json` — Complete SWE-ABS evaluation results for 39 agents across 500 instances.
- `per_agent/<agent>.json` — Individual Oracle 2 verdicts for each selected agent.
- `per_agent/<agent>.csv` — CSV versions of the individual agent results.

The complete SWE-ABS verdict file has the following SHA-256 hash (abbreviated):

`8c9d31cc…650228d`

### 3. Keel-Generated Records

**Directory:** `3_records/`

Each agent has a separate JSONL file containing 500 records.

Each record includes:

- `orig` — Original test evaluation label (Oracle 1).
- `abs` — Strengthened test evaluation label (Oracle 2).
- 14 extracted features.
- Generated patch information and diff.

These records connect the two evaluation oracles and provide the foundation for the subsequent silent failure analysis.

### 4. Final Dataset

**Directory:** `4_dataset/`

| File | Description |
|---|---|
| `patches.jsonl` | Consolidated dataset containing 2,500 rows |
| `agents.csv` | Agent information and associated dataset metadata |
| `README.md` | Dataset documentation and datasheet |
| `LICENSE` | CC BY 4.0 license |
| `fetch_patches.py` | Script for retrieving patch files |

### 5. Silent Failure Analysis (RQ2)

**Directory:** `5_silent_failure_results/`

This directory contains the outputs for Research Question 2 (RQ2) and the silent failure risk prediction model.

**Files included:**

| File | Description |
|---|---|
| `Results/rates_agent.csv` | Silent failure rates grouped by agent (14.8%–25.7%). |
| `Results/rates_difficulty.csv` | Silent failure rates grouped by issue difficulty. |
| `Results/rates_repo.csv` | Silent failure rates grouped by repository. |
| `Results/silent_rate.svg` | SVG visualization of the silent failure rate per agent. |
| `Results/train_data.csv` | Training data: 1,791 Oracle 1-passing patches, 12 RQ2 + 8 agreement features, label (380 silent failures). |
| `Results/model_risk_list.csv` | Out-of-fold risk score for each patch from the best model. |
| `Codes/colab_train.ipynb` | Google Colab notebook that trains the models. |
| `Codes/export_train_data.py`, `Codes/agreement.py` | Scripts that rebuild the training data and run the agreement analysis. |
| `PLAN.md` | Pre-registered plan of the agreement analysis. |
| `README.md` | Documentation of the analysis, methodology and results. |

The best model (logistic regression on 12 + agreement + repo/difficulty features) reaches AUROC 0.728 (95% CI 0.683–0.773); see `5_silent_failure_results/README.md` for all results.

### 6. Research Notes and Sources

**Directory:** `6_notes/`

| File | Description |
|---|---|
| `SOURCES.md` | Original file locations, source references, hashes, dataset counts, and discrepancies |
| `fetch.log` | Log of file retrieval and download operations |
| `gap2-analysis-plan.md` | Analysis plan for Gap 2 |

## 3. Dataset Statistics

The following table summarizes the Oracle 1 and Oracle 2 evaluation results for the five selected agents.

| Agent | Patches | Oracle 1 Passed | Oracle 2 Passed | Silent Failures | Trajectories |
|---|---:|---:|---:|---:|---:|
| OpenHands-GPT5 | 499 | 359 | 306 | 53 | 500 |
| Warp | 497 | 355 | 263 | 91 | 497 |
| TRAE | 500 | 353 | 271 | 82 | 500 |
| Moatless | 497 | 354 | 281 | 73 | 500 |
| mini-SWE-agent | 500 | 372 | 290 | 81 | 500 |
| **Total** | **2,493** | **1,793** | **1,411** | **380** | **2,497** |

Silent failures = patches that pass Oracle 1 but fail Oracle 2. The silent failure analysis uses the
1,791 Oracle 1-passing patches that also have an Oracle 2 label (one Warp and one mini-SWE-agent patch
have no Oracle 2 verdict), so the overall silent failure rate is 380 / 1,791 = 21.2%.

### Selected Agents

The five agents included in this collection are:

1. `20250807_openhands_gpt5`
2. `20250623_warp`
3. `20250519_trae`
4. `20250611_moatless_claude-4-sonnet-20250514`
5. `20251124_mini-v1.16.0_claude-opus-4-5-20251101`

## 4. Important Notes

- This directory contains copies of the original experimental files; it does not replace or modify the original data.
- The Oracle 1 and Oracle 2 results are preserved separately.
- The five-agent dataset is extracted from the larger SWE-ABS evaluation covering 39 agents.
- The final dataset contains 2,500 rows, while the total number of available patches is 2,493. These counts represent different artifacts and should not be treated as interchangeable.
- Some agents have fewer than 500 generated patches or trajectories. Missing outputs should not be interpreted as successful evaluations.
- For the exact source paths, checksums, dataset counts, and known discrepancies, refer to `6_notes/SOURCES.md`.

## 5. Reproducing the Results

These directories are organized copies of previously generated outputs. If any file needs to be regenerated, use the original source files and the corresponding `keel eval ...` command.

Refer to:

- `6_notes/SOURCES.md` — Original sources and reproduction references.
- `6_notes/fetch.log` — File retrieval history.
- `6_notes/gap2-analysis-plan.md` — Gap 2 analysis procedure.

**Please use the original source directories and evaluation pipeline for reproducibility rather than treating this collection as the original execution environment.**
