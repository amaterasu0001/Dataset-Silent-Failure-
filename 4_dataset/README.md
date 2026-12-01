---
license: cc-by-4.0
language:
- en
pretty_name: Silent Failures in Published Agent Patches
size_categories:
- 1K<n<10K
task_categories:
- text-classification
tags:
- swe-bench
- software-engineering
- program-repair
- code-agents
- test-adequacy
configs:
- config_name: default
  data_files:
  - split: train
    path: patches.jsonl
---

# Silent Failures in Published Agent Patches (v1)

## Summary

2500 patches from 5 SWE-bench Verified leaderboard agents (500 issues each), each with two
correctness labels: the official SWE-bench tests (Oracle 1) and the SWE-ABS strengthened tests (Oracle 2).
380 patches pass the official tests but fail the strengthened ones (21.2% of the 1793
officially passing patches): *potential silent failures*.

| Agent | Name | Official pass | Strengthened pass | Potential silent failures | No patch |
|---|---|---|---|---|---|
| `20250519_trae` | TRAE | 353 | 271 | 82 | 0 |
| `20250611_moatless_claude-4-sonnet-20250514` | Moatless Tools + Claude 4 Sonnet | 354 | 281 | 73 | 3 |
| `20250623_warp` | Warp | 355 | 263 | 91 | 3 |
| `20250807_openhands_gpt5` | OpenHands + GPT-5 | 359 | 306 | 53 | 1 |
| `20251124_mini-v1.16.0_claude-opus-4-5-20251101` | Claude 4.5 Opus (20251101) (medium) | 372 | 290 | 81 | 8 |

## Files

- `patches.jsonl`: one row per (agent, issue): `instance_id`, `agent_id`, `repo`, `difficulty`, `no_patch`,
  `orig_pass`, `abs_pass` (null when SWE-ABS gave no verdict), `potential_silent_failure`, `features`
  (12 signals: diff size and shape, issue–patch overlap, agent trajectory statistics), `diff_hash`,
  `patch_url`, `trajectory_url`.
- `agents.csv`: per-agent metadata and counts.
- `fetch_patches.py`: downloads the patches (and trajectories with `--trajs`) from the public bucket.
- `LICENSE`: the license of this dataset.

## How it was built

1. Issues: SWE-bench Verified (500 tasks).
2. Patches and official results: the agents' published submissions (swe-bench/experiments, results.json; per-instance
   report.json where results.json is missing) and the public bucket `swe-bench-submissions`.
3. Strengthened-test labels: SWE-ABS's published per-instance verdicts (`data/swe_abs_per_instance_verdicts.json`,
   SHA-256 8c9d31cca70b02852144111e85f72bfe749d6a95745556b156b984c5d650228d). Patches that already fail the official
   tests are not re-run by SWE-ABS and are labelled as failing.
4. Features: computed by Keel (`keel/eval/signals_ext.py`) from the patch, the issue text and the trajectory.
5. Export: `keel eval release` (Keel, keel_01 repository).

## Known limitations

- The strengthened tests can themselves be wrong; "silent failure" is potential until a human checks it. A human
  audit of a random sample (one agent) is planned; TODO: report its confirmation rate here.
- All five agents are strong (353–372 of 500 resolved); weaker agents may behave differently.
- SWE-bench Verified issues may be in model training data (contamination).
- For two patches SWE-ABS gave no strengthened verdict (`abs_pass` is null). For one Warp issue the official
  result and SWE-ABS's own original run disagree; the official result is used.

## License

What the sources say (checked 2026-11-30):

| Source | License found |
|---|---|
| SWE-bench code (github.com/SWE-bench/SWE-bench) | MIT |
| SWE-bench Verified dataset card (Hugging Face) | none declared |
| swe-bench/experiments repository (submissions, results.json) | no LICENSE file found |
| The five submissions (README, metadata.yaml) | no terms stated |
| SWE-ABS code and `data/swe_abs_per_instance_verdicts.json` (github.com/OpenAgentEval/SWE-ABS) | MIT |
| SWE-ABS strengthened tests (Hugging Face) | Apache-2.0 |

So this export ships only what we produced or what is under a permissive license: instance ids and issue metadata,
our features, the oracle labels (the strengthened-test labels with attribution to SWE-ABS, MIT), hashes, and URLs.
Patch text and trajectories are not redistributed, because no license grants that; `fetch_patches.py` downloads
them from the public bucket.

**This dataset (labels, features, metadata) is released under Creative Commons Attribution 4.0 International (CC BY 4.0).**
The strengthened-test labels are derived from SWE-ABS (MIT). Please also cite SWE-bench and SWE-ABS.

## Citation

A paper describing this dataset is in preparation; until then please cite this dataset by its Hugging Face URL,
together with:

- Jimenez et al., *SWE-bench: Can Language Models Resolve Real-World GitHub Issues?*, ICLR 2024.
- Yu et al., *SWE-ABS: Adversarial Benchmark Strengthening Exposes Inflated Success Rates on Test-based
  Benchmark*, ICML 2026 (arXiv:2603.00520).
