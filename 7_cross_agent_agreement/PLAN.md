# Cross-agent agreement: analysis plan

Written 2026-12-02, before any agreement feature was computed or looked at. The RQ2 baseline numbers
(`5_silent_failure_results/`) were already known: 12 features 0.703, 12 features + repo + difficulty 0.726
(both reproduced exactly from `3_records/` before writing this plan).

## Question

When several agents patch the same issue, does a patch's agreement with the other agents' patches
separate potential silent failures from passing patches, beyond the 12 RQ2 features and beyond repo and
difficulty?

## Data

- Same rows as RQ2: `3_records/*.jsonl` (5 agents × 500 issues), issue metadata from
  `1_oracle1/verified.jsonl`.
- Evaluated set: the 1,791 orig-passing, non-gated, abs-labelled patches; 380 potential silent failures
  (orig passes, SWE-ABS fails).
- Peers of a patch: the other agents' non-empty patches for the same issue, **including patches that fail
  the official tests**. No peer label is used by the primary features.

## Features (group `agreement`)

All computed from the patch text only (`codes/keel/diffutil.py` for parsing).

| Feature | Definition |
|---|---|
| `ag_file_jaccard_mean` | mean Jaccard, over peers, of the sets of changed files |
| `ag_same_files` | number of peers whose changed-file set is identical |
| `ag_loc_jaccard_mean` | mean Jaccard of changed locations; a location is (file, hunk-header function context), or (file, 50-line bucket of the hunk start) when the header has no context |
| `ag_token_jaccard_mean` | mean Jaccard of changed-token sets (`changed_tokens`) |
| `ag_token_jaccard_max` | max of the same over peers |
| `ag_exact_dup` | number of peers with the same normalised diff (`normalized_diff`) |
| `ag_size_logratio` | log((changed lines + 1) / (median peer changed lines + 1)); > 0 means larger than peers |
| `ag_n_peers` | number of peers with a patch |

With no peers, the similarity features are 0. Direction for single-feature AUROC: higher value ⇒
silent failure, so AUROC < 0.5 means the feature points the other way (expected for the similarity
features: less agreement ⇒ more silent failures).

Secondary, label-using feature, reported separately and never in the primary comparison:
`ag_peer_orig_pass_frac` = fraction of peers that pass the official tests. It uses other agents'
official-test results (not SWE-ABS results), which a team would only have if it ran the official tests on
every candidate.

## Analyses

Same conventions as RQ2: 5-fold CV with folds made of whole issues (seed 0), L2 logistic regression
(`keel.scoring.Scorer`), 95% CI from 1,000 issue-level bootstrap resamples (seed 0).

1. **Single features.** AUROC of each agreement feature, pooled and per agent, CI and SE-based p-value,
   Benjamini–Hochberg across the agreement features × sets, q = 0.05.
2. **Models (pooled).**
   - A: 12 features (baseline)
   - B: agreement only
   - C: 12 + agreement
   - D: 12 + repo + difficulty (baseline with confounders)
   - E: 12 + agreement + repo + difficulty
   - S: 12 + agreement + `ag_peer_orig_pass_frac` (secondary)
3. **Paired difference.** AUROC(C) − AUROC(A) and AUROC(E) − AUROC(D), each computed on the same
   issue-bootstrap resamples, with a 95% percentile CI. **Primary result: E − D.** Agreement "adds signal"
   only if the CI lower bound of E − D is above 0.
4. **Per agent.** C vs A within each agent (CV inside the agent's patches).
5. **Leave one agent out.** Train on four agents, score the fifth, 12 features vs 12 + agreement.

## Reporting rules

- Report every feature, set and model, whatever the result. A null result is reported as a finding.
- The command and its output folder are the record: `python 7_cross_agent_agreement/agreement.py`.
