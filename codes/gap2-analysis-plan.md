# Gap 2 analysis plan: silent failures in published agent patches

Written 2026-11-30, before any RQ2 result was computed. The descriptive counts below (how many
patches pass each oracle) were already known from building the records; no feature-level or
model-level result had been looked at.

## Data

- Records: `results/agents/<agent>.jsonl`, five SWE-bench Verified submissions, 500 issues each
  (2,500 records): `20250807_openhands_gpt5`, `20250623_warp`, `20250519_trae`,
  `20250611_moatless_claude-4-sonnet-20250514`, `20251124_mini-v1.16.0_claude-opus-4-5-20251101`.
- Oracle 1 (`orig`): official SWE-bench result (results.json; report.json for mini-SWE-agent).
- Oracle 2 (`abs`): SWE-ABS strengthened tests, from their published per-instance verdicts.
- Issue metadata (repo, difficulty): `results/verified.jsonl`.
- 39-agent context: `data/sweabs/swe_abs_per_instance_verdicts.json`.

## Definitions

- **Potential silent failure (positive):** `orig` passes and `abs` fails.
- **Passing patch (negative):** `orig` passes and `abs` passes.
- **Excluded from RQ2:** patches that fail `orig`, patches with no patch (gated), and patches with
  no `abs` label (2 records).
- Unit of analysis: one patch (agent × issue). Cluster: the issue, because the five agents' patches
  for the same issue are not independent. All confidence intervals resample issues, not patches.
- "Potential" because the strengthened tests can themselves be wrong; the human audit (OpenHands
  only) measures how many are confirmed.

## Signals

The 12 non-constant features from `keel/eval/signals_ext.py`, in three groups:

| Group | Features |
|---|---|
| diff | `log_diff_size`, `n_files`, `n_hunks`, `touches_tests` |
| issue | `issue_token_overlap`, `issue_file_mention`, `issue_identifier_hits` |
| trajectory | `has_traj`, `traj_log_steps`, `traj_test_runs`, `traj_log_files_viewed`, `traj_edit_steps` |

`has_judge` / `judge_correct_prob` are constant (no LLM judge was run) and are left out.

## Analyses

1. **Descriptive.** Silent-failure rate (positives / (positives + negatives)) per agent, per repo,
   per difficulty; distribution over issues of how many agents produce a silent failure; the same
   rate for all 39 agents in the SWE-ABS file.
2. **Single features (RQ2a).** AUROC of each feature for positives vs negatives (higher value ⇒
   silent failure; AUROC < 0.5 means the feature points the other way). 95% percentile CI from
   1,000 issue-level bootstrap resamples; two-sided p-value from the bootstrap standard error
   (z = (AUROC − 0.5) / SE), because a count-based bootstrap p cannot go below 1/1001 and would make
   the correction below unreachable for 72 tests. Benjamini–Hochberg correction across all
   features × sets (five agents + pooled), q = 0.05.
   *(Amended 2026-11-30, while testing the code on synthetic data and before the real run: the
   p-value method was changed from count-based to SE-based for the reason above.)*
3. **Model.** L2 logistic regression (Keel's `Scorer`) on all 12 features, 5-fold cross-validation
   with folds made of whole issues; AUROC of the out-of-fold scores with an issue-bootstrap CI.
   Pooled and per agent.
4. **Ablation.** The same model on each group alone and on all groups.
5. **Transfer.** Leave one agent out: train on the other four, test on it.
6. **Label noise and the score (RQ2b).** Score trained on all non-gated patches with `orig` labels
   (what a team has in practice) versus with `abs` labels; compare how well each ranks silent
   failures among orig-passing patches, and the rank correlation of the two scores.
7. **Confounders.** Repo and difficulty one-hot alone, and added to the 12 features, to see whether
   the signals do more than recognise hard issues or particular repositories.

## Reporting rules

- Report every feature and every set, not only significant ones.
- Report pooled and per-agent results side by side.
- Fixed seed (0) for folds and bootstrap; the command and its output folder are the record.
- Output: `keel eval rq2 ... --out-dir results/rq2` (CSV tables, SVG charts, README).
