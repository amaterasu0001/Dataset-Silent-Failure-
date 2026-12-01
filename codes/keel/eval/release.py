"""Gap 2 dataset export: one row per (agent, SWE-bench Verified issue) with both oracle labels and features.

By default the export carries labels, features, hashes and download URLs, not the patch text or the
trajectories: those were written by the submitters, so redistributing them depends on each submission's
terms (see the datasheet). `include_diffs=True` adds the patch text for local or permitted use.
"""

from __future__ import annotations

import csv
import json
import re
from collections import Counter
from pathlib import Path

from .records import label as rec_label

S3 = "https://swe-bench-submissions.s3.amazonaws.com"
EXPERIMENTS = "https://github.com/swe-bench/experiments/tree/main/evaluation/verified"


def _meta(submissions_root: Path | None, agent: str) -> dict:
    """Name, model and S3 prefix from the downloaded metadata.yaml (flat YAML, no parser needed)."""
    out = {"name": agent, "model": "", "split": "verified"}
    p = submissions_root / agent / "metadata.yaml" if submissions_root else None
    if not p or not p.exists():
        return out
    text = p.read_text(encoding="utf-8", errors="replace")
    m = re.search(r"^\s+name:\s*['\"]?(.+?)['\"]?\s*$", text, re.M)
    if m:
        out["name"] = m.group(1)
    m = re.search(r"^\s+model:\s*\n\s+-\s*(\S+)", text, re.M)
    if m:
        out["model"] = m.group(1)
    m = re.search(r"logs:\s*s3://swe-bench-submissions/([^/\s]+)/", text)
    if m:
        out["split"] = m.group(1)
    return out


def _traj_name(submissions_root: Path | None, agent: str, iid: str) -> str | None:
    """Relative trajectory path inside the submission (as downloaded), or None."""
    if not submissions_root:
        return None
    d = submissions_root / agent / "trajs"
    for p in sorted(d.glob(f"{iid}*")):
        if p.is_dir():
            inner = sorted(q for q in p.iterdir() if q.is_file())
            return f"trajs/{iid}/{inner[0].name}" if inner else None
        return f"trajs/{p.name}"
    return None


def export(records_by_agent: dict[str, list[dict]], instances: dict[str, dict], out_dir: str | Path,
           submissions_root: str | Path | None = None, include_diffs: bool = False, version: str = "v1",
           license_id: str = "cc-by-4.0", log=print) -> dict:
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    root = Path(submissions_root) if submissions_root else None
    rows, agents = [], []
    for agent, recs in sorted(records_by_agent.items()):
        meta = _meta(root, agent)
        base = f"{S3}/{meta['split']}/{agent}"
        cnt = Counter()
        for r in recs:
            inst = instances.get(r["task_id"], {})
            for c in r["candidates"]:
                orig, ab = rec_label(c, "orig"), rec_label(c, "abs")
                no_patch = bool(c["gates"])
                silent = (orig is False and ab is True and not no_patch)
                cnt["patches"] += 1
                cnt["orig_pass"] += orig is False
                cnt["abs_pass"] += ab is False
                cnt["silent"] += silent
                cnt["no_patch"] += no_patch
                cnt["abs_missing"] += ab is None
                traj = _traj_name(root, agent, r["task_id"])
                row = {"instance_id": r["task_id"], "agent_id": agent, "repo": inst.get("repo", ""),
                       "difficulty": inst.get("difficulty", ""), "no_patch": no_patch,
                       "orig_pass": None if orig is None else not orig,
                       "abs_pass": None if ab is None else not ab,
                       "potential_silent_failure": silent,
                       "features": {k: v for k, v in c["features"].items() if k not in ("has_judge", "judge_correct_prob")},
                       "diff_hash": c.get("diff_hash", ""),
                       "patch_url": None if no_patch else f"{base}/logs/{r['task_id']}/patch.diff",
                       "trajectory_url": f"{base}/{traj}" if traj else None}
                if include_diffs:
                    row["diff"] = c.get("diff", "")
                rows.append(row)
        agents.append({"agent_id": agent, "name": meta["name"], "model": meta["model"], "s3_prefix": f"{meta['split']}/{agent}",
                       "submission_url": f"{EXPERIMENTS}/{agent}", **cnt})
    with open(out / "patches.jsonl", "w", encoding="utf-8") as f:
        for row in rows:
            f.write(json.dumps(row, ensure_ascii=False) + "\n")
    with open(out / "agents.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(agents[0]))
        w.writeheader()
        w.writerows(agents)
    (out / "fetch_patches.py").write_text(FETCH_SCRIPT, encoding="utf-8")
    tot = Counter()
    for a in agents:
        tot.update({k: v for k, v in a.items() if isinstance(v, int)})
    (out / "README.md").write_text(card_header(license_id) + datasheet(agents, dict(tot), version, include_diffs, license_id),
                                   encoding="utf-8")
    if license_id == "cc-by-4.0":
        (out / "LICENSE").write_text(CC_BY_4, encoding="utf-8")
    log(f"release: {len(rows)} rows, {tot['silent']} potential silent failures -> {out}")
    return {"rows": len(rows), "agents": agents, "totals": dict(tot)}


FETCH_SCRIPT = '''"""Download the patches (and optionally trajectories) listed in patches.jsonl.

    python fetch_patches.py [--trajs] [--out downloads]

Files come from the public SWE-bench submissions bucket; check each submission's terms before reuse.
"""
import argparse, json, pathlib, urllib.request

ap = argparse.ArgumentParser()
ap.add_argument("--out", default="downloads")
ap.add_argument("--trajs", action="store_true")
a = ap.parse_args()
here = pathlib.Path(__file__).parent
for line in open(here / "patches.jsonl", encoding="utf-8"):
    r = json.loads(line)
    for key in ["patch_url"] + (["trajectory_url"] if a.trajs else []):
        url = r.get(key)
        if not url:
            continue
        dest = pathlib.Path(a.out) / r["agent_id"] / r["instance_id"] / url.rsplit("/", 1)[-1]
        if dest.exists():
            continue
        dest.parent.mkdir(parents=True, exist_ok=True)
        urllib.request.urlretrieve(url, dest)
'''


LICENSE_NAMES = {"cc-by-4.0": "Creative Commons Attribution 4.0 International (CC BY 4.0)"}
CC_BY_4 = """The labels, features and metadata in this dataset are licensed under the Creative Commons
Attribution 4.0 International License (CC BY 4.0): https://creativecommons.org/licenses/by/4.0/

You may share and adapt them for any purpose, including commercially, if you give appropriate credit.

The strengthened-test labels are derived from SWE-ABS (https://github.com/OpenAgentEval/SWE-ABS, MIT License).
Patch text and agent trajectories are NOT part of this dataset; they belong to the original submitters and are
only referenced by URL.
"""


def card_header(license_id: str) -> str:
    """Hugging Face dataset card front matter."""
    return f"""---
license: {license_id}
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

"""


def datasheet(agents: list[dict], tot: dict, version: str, include_diffs: bool, license_id: str = "cc-by-4.0") -> str:
    rows = "\n".join(f"| `{a['agent_id']}` | {a['name']} | {a['orig_pass']} | {a['abs_pass']} | {a['silent']} | "
                     f"{a['no_patch']} |" for a in agents)
    rate = tot["silent"] / tot["orig_pass"] if tot.get("orig_pass") else float("nan")
    return f"""# Silent Failures in Published Agent Patches ({version})

## Summary

{tot['patches']} patches from {len(agents)} SWE-bench Verified leaderboard agents (500 issues each), each with two
correctness labels: the official SWE-bench tests (Oracle 1) and the SWE-ABS strengthened tests (Oracle 2).
{tot['silent']} patches pass the official tests but fail the strengthened ones ({rate:.1%} of the {tot['orig_pass']}
officially passing patches): *potential silent failures*.

| Agent | Name | Official pass | Strengthened pass | Potential silent failures | No patch |
|---|---|---|---|---|---|
{rows}

## Files

- `patches.jsonl`: one row per (agent, issue): `instance_id`, `agent_id`, `repo`, `difficulty`, `no_patch`,
  `orig_pass`, `abs_pass` (null when SWE-ABS gave no verdict), `potential_silent_failure`, `features`
  (12 signals: diff size and shape, issue–patch overlap, agent trajectory statistics), `diff_hash`,
  `patch_url`, `trajectory_url`.{" Also `diff` (patch text)." if include_diffs else ""}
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

**This dataset (labels, features, metadata) is released under {LICENSE_NAMES.get(license_id, license_id)}.**
The strengthened-test labels are derived from SWE-ABS (MIT). Please also cite SWE-bench and SWE-ABS.

## Citation

A paper describing this dataset is in preparation; until then please cite this dataset by its Hugging Face URL,
together with:

- Jimenez et al., *SWE-bench: Can Language Models Resolve Real-World GitHub Issues?*, ICLR 2024.
- Yu et al., *SWE-ABS: Adversarial Benchmark Strengthening Exposes Inflated Success Rates on Test-based
  Benchmark*, ICML 2026 (arXiv:2603.00520).
"""
