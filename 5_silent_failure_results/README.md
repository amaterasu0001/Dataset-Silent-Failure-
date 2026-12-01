# RQ2: signals for potential silent failures

1791 orig-passing patches from 5 agents, 380 potential silent failures (orig passes, SWE-ABS fails). Intervals resample issues (1000 resamples, seed 0). Plan: docs/gap2-analysis-plan.md.

## Rates per agent

| agent | orig_pass | silent | rate |
|---|---|---|---|
| 20251124_mini-v1.16.0_claude-opus-4-5-20251101 | 371 | 81 | 0.218 |
| 20250807_openhands_gpt5 | 359 | 53 | 0.148 |
| 20250611_moatless_claude-4-sonnet-20250514 | 354 | 73 | 0.206 |
| 20250623_warp | 354 | 91 | 0.257 |
| 20250519_trae | 353 | 82 | 0.232 |

## Rates per difficulty

| difficulty | orig_pass | silent | rate |
|---|---|---|---|
| 15 min - 1 hour | 896 | 229 | 0.256 |
| <15 min fix | 816 | 120 | 0.147 |
| 1-4 hours | 75 | 27 | 0.360 |
| >4 hours | 4 | 4 | 1.000 |

## Issues by number of agents with a silent failure

| agents_with_silent_failure | issues |
|---|---|
| 0 | 256 |
| 1 | 57 |
| 2 | 47 |
| 3 | 23 |
| 4 | 20 |
| 5 | 16 |
| all orig-passing agents | 43 |

All 39 SWE-ABS agents: 2682 of 14439 re-evaluated patches fail the strengthened tests (18.6%).

## Single features (pooled)

| group | feature | auroc | ci_low | ci_high | q_bh | mean_silent | mean_passing |
|---|---|---|---|---|---|---|---|
| diff | log_diff_size | 0.690 | 0.651 | 0.731 | 0.000 | 2.792 | 2.141 |
| diff | n_files | 0.593 | 0.562 | 0.625 | 0.000 | 1.655 | 1.323 |
| diff | n_hunks | 0.627 | 0.584 | 0.667 | 0.000 | 2.811 | 1.906 |
| diff | touches_tests | 0.493 | 0.479 | 0.507 | 0.490 | 0.100 | 0.113 |
| issue | issue_token_overlap | 0.369 | 0.326 | 0.415 | 0.000 | 0.275 | 0.392 |
| issue | issue_file_mention | 0.459 | 0.421 | 0.496 | 0.062 | 0.181 | 0.265 |
| issue | issue_identifier_hits | 0.565 | 0.524 | 0.610 | 0.009 | 1.993 | 1.834 |
| trajectory | has_traj | 0.500 | 0.500 | 0.500 | 1.000 | 1.000 | 1.000 |
| trajectory | traj_log_steps | 0.619 | 0.575 | 0.659 | 0.000 | 3.684 | 3.517 |
| trajectory | traj_test_runs | 0.534 | 0.498 | 0.569 | 0.100 | 5.705 | 4.875 |
| trajectory | traj_log_files_viewed | 0.537 | 0.497 | 0.576 | 0.100 | 1.659 | 1.575 |
| trajectory | traj_edit_steps | 0.584 | 0.550 | 0.618 | 0.000 | 6.976 | 5.425 |

## Model (all 12 features, 5-fold CV by issue)

| set | auroc | ci_low | ci_high | n | positives |
|---|---|---|---|---|---|
| (pooled) | 0.703 | 0.656 | 0.749 | 1791 | 380 |
| 20250519_trae | 0.687 | 0.623 | 0.746 | 353 | 82 |
| 20250611_moatless_claude-4-sonnet-20250514 | 0.616 | 0.544 | 0.686 | 354 | 73 |
| 20250623_warp | 0.704 | 0.638 | 0.766 | 354 | 91 |
| 20250807_openhands_gpt5 | 0.719 | 0.642 | 0.786 | 359 | 53 |
| 20251124_mini-v1.16.0_claude-opus-4-5-20251101 | 0.735 | 0.664 | 0.804 | 371 | 81 |

## Ablation (pooled)

| features | auroc | ci_low | ci_high |
|---|---|---|---|
| diff | 0.700 | 0.658 | 0.743 |
| issue | 0.677 | 0.632 | 0.721 |
| trajectory | 0.614 | 0.570 | 0.654 |
| all | 0.703 | 0.656 | 0.749 |
| repo + difficulty only | 0.689 | 0.637 | 0.739 |
| all + repo + difficulty | 0.726 | 0.681 | 0.770 |

## Leave one agent out

| held_out | auroc | ci_low | ci_high | within_agent_auroc |
|---|---|---|---|---|
| 20250519_trae | 0.703 | 0.634 | 0.768 | 0.687 |
| 20250611_moatless_claude-4-sonnet-20250514 | 0.684 | 0.621 | 0.747 | 0.616 |
| 20250623_warp | 0.683 | 0.618 | 0.740 | 0.704 |
| 20250807_openhands_gpt5 | 0.740 | 0.676 | 0.805 | 0.719 |
| 20251124_mini-v1.16.0_claude-opus-4-5-20251101 | 0.733 | 0.671 | 0.793 | 0.735 |

## Score trained on orig vs abs labels

| score | auroc | ci_low | ci_high | spearman_between_scores |
|---|---|---|---|---|
| trained on orig labels | 0.693 | 0.652 | 0.733 | 0.962 |
| trained on abs labels | 0.706 | 0.661 | 0.748 | 0.962 |
