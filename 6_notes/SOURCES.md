# Data sources (Keel thesis, Gap 1 + Gap 2)

Downloaded: 2026-11-30, with `keel_01` branch `testing`, commit `a42d354`
(Keel commands run from the project venv `keel_01\.venv`).

| Item | URL | Downloaded | SHA-256 / count | License |
|---|---|---|---|---|
| SWE-bench Verified rows → `results/verified.jsonl` | https://huggingface.co/datasets/SWE-bench/SWE-bench_Verified | 2026-11-30 | 500 rows | see dataset card |
| SWE-ABS per-instance verdicts → `data/sweabs/swe_abs_per_instance_verdicts.json` | https://github.com/OpenAgentEval/SWE-ABS/blob/main/data/swe_abs_per_instance_verdicts.json | 2026-11-30 | 8c9d31cca70b02852144111e85f72bfe749d6a95745556b156b984c5d650228d · 6,178,762 bytes · 19,500 records (39 agents × 500) | see SWE-ABS repo |
| 20250807_openhands_gpt5 | https://github.com/swe-bench/experiments/tree/main/evaluation/verified/20250807_openhands_gpt5 | 2026-11-30 | 499 patches (1 no_generation), 498 report.json, 500 trajectories (.json, 83 MB folder), 359 resolved → results/agents/20250807_openhands_gpt5.jsonl (500 records) | see submission README |
| 20250623_warp | https://github.com/swe-bench/experiments/tree/main/evaluation/verified/20250623_warp | 2026-11-30 | 497 patches (3 no_generation), 494 report.json (flat format), 497 trajectories (.txt, 53 MB folder), 355 resolved → 500 records | see submission README |
| 20250519_trae | https://github.com/swe-bench/experiments/tree/main/evaluation/verified/20250519_trae | 2026-11-30 | 500 patches, 500 report.json, 500 trajectories (.json, 90 MB folder), 353 resolved → 500 records | see submission README |
| 20250611_moatless_claude-4-sonnet-20250514 | https://github.com/swe-bench/experiments/tree/main/evaluation/verified/20250611_moatless_claude-4-sonnet-20250514 | 2026-11-30 | 497 patches (3 no_generation), 497 report.json, 500 trajectories (trajs/<id>/trajectory.json, 987 MB folder), 354 resolved → 500 records | see submission README |
| 20251124_mini-v1.16.0_claude-opus-4-5-20251101 | s3://swe-bench-submissions/bash-only/20251124_mini-v1.16.0_claude-opus-4-5-20251101 (swe-bench/experiments has only metadata.yaml) | 2026-11-30 | 500 patches, 500 report.json, 500 trajectories (trajs/<id>/<id>.traj.json, 92 MB folder), 372 resolved from report.json (matches SWE-ABS original_tests_passed) → 500 records | see metadata.yaml |

Patches and trajectories come from `s3://swe-bench-submissions/verified/<agent>/{logs,trajs}`.
Only `patch.diff` and `report.json` are kept from each `logs/<instance>/` folder.

## Checks (2026-11-30)

- `results/verified.jsonl`: 500 rows. SWE-ABS verdicts SHA-256 matches the GitHub LFS pointer.
- Original passes in the records match each `results.json` (359 / 355 / 353 / 354).
- Against SWE-ABS `original_tests_passed`: OpenHands, TRAE and Moatless agree on all 500.
  Warp differs on 2 instances (totals still 355): `astropy__astropy-7606` is unresolved in results.json
  but passed in SWE-ABS's own run (and then failed the strengthened tests); `psf__requests-5414` is
  resolved in results.json but init_fail in SWE-ABS (so it has no abs label). Use results.json as the
  orig label and report these two.
- Trajectory features (`has_traj`): read for all five agents (OpenHands 500, TRAE 500, Moatless 500,
  mini-SWE-agent 500, Warp 497; Warp has no trajectory for its 3 empty patches).
- abs labels (`keel eval abs-labels <records> --verdicts data/sweabs/swe_abs_per_instance_verdicts.json`):
  2,500 records, 2 without an abs label (Warp psf__requests-5414: init_fail in SWE-ABS; mini
  1 SWE-ABS error). orig pass 1,793 · abs pass 1,411 · orig pass but abs fail (potential silent
  failure) 380. SWE-ABS counts 381; the difference is Warp astropy__astropy-7606, which results.json
  marks as unresolved.

## Per-agent SWE-ABS verdicts (2026-11-30)

`data/sweabs/per_agent/<agent>.json` and `.csv`: the records of `swe_abs_per_instance_verdicts.json`
for each of the five agents, 500 rows each, sorted by instance_id. The JSON keeps the same shape
(`{"metadata": ..., "records": [...]}`) plus per-agent counts and the source SHA-256, so
`keel eval abs-labels <records> --verdicts data/sweabs/per_agent/<agent>.json` works and gives the
same labels as the combined file (checked for OpenHands, Warp and mini-SWE-agent).
The combined file is kept unchanged.

| Agent | passed | failed | not_run | error | original passed |
|---|---|---|---|---|---|
| 20250807_openhands_gpt5 | 306 | 53 | 141 | 0 | 359 |
| 20250623_warp | 263 | 92 | 145 | 0 | 355 |
| 20250519_trae | 271 | 82 | 147 | 0 | 353 |
| 20250611_moatless_claude-4-sonnet-20250514 | 281 | 73 | 146 | 0 | 354 |
| 20251124_mini-v1.16.0_claude-opus-4-5-20251101 | 290 | 81 | 128 | 1 | 372 |

## Code changes made for this download (keel_01, not committed)

- `keel/eval/fetch.py`: downloads trajectories stored as `trajs/<instance>/<file>` (Moatless, mini);
  works without results.json when metadata.yaml exists, and takes the S3 path from metadata.yaml when
  the default path is empty (mini-SWE-agent under bash-only/).
- `keel/eval/experiments_repo.py`: reads report.json written at the top level (Warp).
- `keel/eval/abs_labels.py` + `cli.py`: `abs-labels --verdicts` imports SWE-ABS's published verdicts;
  patches that already fail the original tests are kept wrong.
- `keel/eval/signals_ext.py`: trajectory actions for Warp text dumps, Moatless nodes, and the bash blocks
  in mini-SWE-agent messages; leading `cd <dir> &&` is ignored, and `sed -i`, `cat >`, `tee`, `patch`,
  `git apply` count as edits.
- `tests/test_thesis.py`: 4 new tests for the above.
