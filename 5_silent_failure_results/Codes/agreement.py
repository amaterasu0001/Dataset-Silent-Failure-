"""Cross-agent agreement as a signal for potential silent failures (plan: PLAN.md).

Run from the repository root:  python 5_silent_failure_results/agreement.py
Reuses the RQ2 code in codes/keel (same rows, folds, model and bootstrap) and writes every table next to
this file. Needs only numpy.
"""

from __future__ import annotations

import glob
import json
import math
import re
import statistics
import sys
from collections import defaultdict
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(ROOT / "codes"))

from keel.diffutil import changed_tokens, jaccard, normalized_diff, parse_diff  # noqa: E402
from keel.eval import records as rec_io  # noqa: E402
from keel.eval import rq2  # noqa: E402
from keel.scoring import Scorer  # noqa: E402

N_BOOT, SEED = 1000, 0
AGREE = ["ag_file_jaccard_mean", "ag_same_files", "ag_loc_jaccard_mean", "ag_token_jaccard_mean",
         "ag_token_jaccard_max", "ag_exact_dup", "ag_size_logratio", "ag_n_peers"]
SECONDARY = "ag_peer_orig_pass_frac"
F12 = list(rq2.FEATURES)
_HDR = re.compile(r"^@@ -(\d+)(?:,\d+)? \+\d+(?:,\d+)? @@ ?(.*)$")


# --- patch summaries -------------------------------------------------------------------------------

def _path(p: str) -> str | None:
    p = p.strip().split("\t")[0]
    if p == "/dev/null":
        return None
    return p[2:] if p.startswith(("a/", "b/")) else p


def locations(diff: str) -> set[tuple[str, str]]:
    """(file, function context of the hunk header) per hunk; a 50-line bucket when there is no context."""
    locs, old, cur = set(), None, None
    for line in diff.splitlines():
        if line.startswith("--- "):
            old = _path(line[4:])
        elif line.startswith("+++ "):
            cur = _path(line[4:]) or old
        else:
            m = _HDR.match(line)
            if m and cur:
                ctx = re.sub(r"\s+", " ", m.group(2)).strip()
                locs.add((cur, ctx or f"L{int(m.group(1)) // 50}"))
    return locs


def summarise(diff: str) -> dict:
    files = parse_diff(diff)
    n_lines = sum(1 for f in files for h in f.hunks for x in h.added + h.removed if x.strip())
    return {"files": frozenset(f.path for f in files), "locs": locations(diff), "toks": changed_tokens(diff),
            "norm": normalized_diff(diff), "lines": n_lines}


def add_agreement(records: list[dict]) -> None:
    """Writes the agreement features into each candidate's `features` (in memory only)."""
    by_issue = defaultdict(list)
    for r in records:
        for c in r["candidates"]:
            by_issue[r["task_id"]].append(c)
    for cands in by_issue.values():
        summ = {id(c): summarise(c["diff"]) for c in cands if c.get("diff")}
        for c in cands:
            peers = [p for p in cands if p is not c and id(p) in summ]
            f = {k: 0.0 for k in AGREE + [SECONDARY]}
            f["ag_n_peers"] = float(len(peers))
            if id(c) in summ and peers:
                me, ps = summ[id(c)], [summ[id(p)] for p in peers]
                tj = [jaccard(me["toks"], p["toks"]) for p in ps]
                f["ag_file_jaccard_mean"] = float(np.mean([jaccard(set(me["files"]), set(p["files"])) for p in ps]))
                f["ag_same_files"] = float(sum(me["files"] == p["files"] for p in ps))
                f["ag_loc_jaccard_mean"] = float(np.mean([jaccard(me["locs"], p["locs"]) for p in ps]))
                f["ag_token_jaccard_mean"] = float(np.mean(tj))
                f["ag_token_jaccard_max"] = float(max(tj))
                f["ag_exact_dup"] = float(sum(me["norm"] == p["norm"] for p in ps))
                f["ag_size_logratio"] = math.log((me["lines"] + 1) / (statistics.median(p["lines"] for p in ps) + 1))
                f[SECONDARY] = float(np.mean([rec_io.label(p, "orig") is False for p in peers]))
            c["features"] = {**c["features"], **f}


# --- statistics ------------------------------------------------------------------------------------

def single_features(rows: list[dict]) -> list[dict]:
    sets = [(rq2.POOLED, rows)] + [(a, [x for x in rows if x["agent"] == a]) for a in sorted({x["agent"] for x in rows})]
    out = []
    for name, rs in sets:
        y = np.array([x["silent"] for x in rs])
        issues = [x["issue"] for x in rs]
        for feat in AGREE + [SECONDARY]:
            v = np.array([float(x["features"][feat]) for x in rs])
            point = rq2.auroc(v, y)
            boots = rq2.issue_bootstrap(issues, lambda idx: rq2.auroc(v[idx], y[idx]), N_BOOT, SEED)
            lo, hi, p = rq2.ci_and_p(point, boots)
            out.append({"set": name, "feature": feat, "primary": feat != SECONDARY, "auroc": point, "ci_low": lo,
                        "ci_high": hi, "p": p, "mean_silent": float(v[y].mean()), "mean_passing": float(v[~y].mean())})
    for primary in (True, False):  # BH within the primary features, and separately for the secondary one
        sub = [r for r in out if r["primary"] is primary]
        for r, q in zip(sub, rq2.benjamini_hochberg([r["p"] for r in sub])):
            r["q_bh"] = q
            r["significant"] = bool(q <= 0.05)
    return out


def paired_diff(rows: list[dict], s_new: list[float], s_base: list[float]) -> dict:
    """AUROC(new) - AUROC(base) on the same issue-bootstrap resamples."""
    y = np.array([x["silent"] for x in rows])
    a, b = np.array(s_new), np.array(s_base)
    point = rq2.auroc(a, y) - rq2.auroc(b, y)
    boots = rq2.issue_bootstrap([x["issue"] for x in rows],
                                lambda idx: rq2.auroc(a[idx], y[idx]) - rq2.auroc(b[idx], y[idx]), N_BOOT, SEED)
    lo, hi, p = rq2.ci_and_p(point, boots, null=0.0)
    return {"delta": point, "ci_low": lo, "ci_high": hi, "p": p}


def fit_score(train: list[dict], test: list[dict], feats: list[str]) -> list[float]:
    sc = Scorer(feature_names=list(feats), weights=[0.0] * len(feats), means=[0.0] * len(feats), stds=[1.0] * len(feats))
    sc.fit(rq2._matrix(train, feats), [0 if x["silent"] else 1 for x in train])
    X = rq2._matrix(test, feats)
    return sc.score_many(X, [False] * len(X))


# --- run -------------------------------------------------------------------------------------------

def main() -> None:
    records = []
    for p in sorted(glob.glob(str(ROOT / "3_records" / "*.jsonl"))):
        records += rec_io.load(p)
    instances = {}
    for line in open(ROOT / "1_oracle1" / "verified.jsonl", encoding="utf-8"):
        r = json.loads(line)
        instances[r["instance_id"]] = r
    add_agreement(records)
    rows = rq2.rq2_rows(rq2.patch_rows(records, instances))
    conf = rq2._with_confounders(rows)
    print(f"{len(rows)} orig-passing patches, {sum(x['silent'] for x in rows)} potential silent failures")

    res = {"n": len(rows), "silent": sum(x["silent"] for x in rows), "n_boot": N_BOOT, "seed": SEED}
    res["single_features"] = single_features(rows)

    cv = rq2.cv_scores
    models = {
        "A: 12 features (baseline)": (rows, cv(rows, F12)),
        "B: agreement only": (rows, cv(rows, AGREE)),
        "C: 12 + agreement": (rows, cv(rows, F12 + AGREE)),
        "D: 12 + repo + difficulty (baseline)": (conf, cv(conf, F12)),
        "E: 12 + agreement + repo + difficulty": (conf, cv(conf, F12 + AGREE)),
        "S: 12 + agreement + peer orig-pass (secondary)": (rows, cv(rows, F12 + AGREE + [SECONDARY])),
    }
    res["models"] = [{"model": k, **rq2._auc_with_ci(rs, s, N_BOOT, SEED)} for k, (rs, s) in models.items()]
    sc = {k[0]: s for k, (_, s) in models.items()}
    res["paired"] = [
        {"comparison": "E - D (primary): agreement on top of 12 + repo + difficulty", **paired_diff(rows, sc["E"], sc["D"])},
        {"comparison": "C - A: agreement on top of 12 features", **paired_diff(rows, sc["C"], sc["A"])},
        {"comparison": "S - C (secondary): peer orig-pass on top of 12 + agreement", **paired_diff(rows, sc["S"], sc["C"])},
    ]

    res["per_agent"] = []
    for a in sorted({x["agent"] for x in rows}):
        rs = [x for x in rows if x["agent"] == a]
        sa, scc = cv(rs, F12), cv(rs, F12 + AGREE)
        res["per_agent"].append({"agent": a, "n": len(rs), "positives": sum(x["silent"] for x in rs),
                                 "auroc_12": rq2._auc_with_ci(rs, sa, 0, SEED)["auroc"],
                                 "auroc_12_agreement": rq2._auc_with_ci(rs, scc, 0, SEED)["auroc"],
                                 **paired_diff(rs, scc, sa)})

    res["leave_one_agent_out"] = []
    for a in sorted({x["agent"] for x in rows}):
        tr = [x for x in rows if x["agent"] != a]
        te = [x for x in rows if x["agent"] == a]
        s0, s1 = fit_score(tr, te, F12), fit_score(tr, te, F12 + AGREE)
        res["leave_one_agent_out"].append({"held_out": a, "auroc_12": rq2._auc_with_ci(te, s0, 0, SEED)["auroc"],
                                           "auroc_12_agreement": rq2._auc_with_ci(te, s1, 0, SEED)["auroc"],
                                           **paired_diff(te, s1, s0)})

    res["features_per_patch"] = [{"agent": x["agent"], "issue": x["issue"], "repo": x["repo"],
                                  "difficulty": x["difficulty"], "silent": x["silent"],
                                  **{f: x["features"][f] for f in AGREE + [SECONDARY]}} for x in rows]

    for name in ("single_features", "models", "paired", "per_agent", "leave_one_agent_out", "features_per_patch"):
        rq2._csv(HERE / f"{name}.csv", res[name])
    (HERE / "results.json").write_text(json.dumps({k: v for k, v in res.items() if k != "features_per_patch"},
                                                  indent=1), encoding="utf-8")
    (HERE / "models.svg").write_text(rq2.bar_chart(
        [(r["model"], r["auroc"], r["ci_low"], r["ci_high"]) for r in res["models"]],
        "Cross-validated AUROC with and without agreement features (pooled, 95% issue-bootstrap CI)", "AUROC",
        ref=0.5), encoding="utf-8")
    pooled = [r for r in res["single_features"] if r["set"] == rq2.POOLED]
    (HERE / "single_features.svg").write_text(rq2.bar_chart(
        [(r["feature"], r["auroc"], r["ci_low"], r["ci_high"]) for r in pooled],
        "Single-feature AUROC of agreement features (pooled; < 0.5 = lower value means silent failure)", "AUROC",
        ref=0.5), encoding="utf-8")

    md = ["# Cross-agent agreement: tables", "",
          f"{res['n']} orig-passing patches, {res['silent']} potential silent failures. "
          f"5-fold CV by issue; 95% CI from {N_BOOT} issue-bootstrap resamples (seed {SEED}). Plan: PLAN.md.", "",
          "## Single features (pooled)", "",
          rq2._md(pooled, ["feature", "auroc", "ci_low", "ci_high", "q_bh", "mean_silent", "mean_passing"]), "",
          "## Models (pooled)", "", rq2._md(res["models"], ["model", "auroc", "ci_low", "ci_high", "n", "positives"]), "",
          "## Paired AUROC difference", "", rq2._md(res["paired"], ["comparison", "delta", "ci_low", "ci_high", "p"]), "",
          "## Per agent (12 vs 12 + agreement)", "",
          rq2._md(res["per_agent"], ["agent", "auroc_12", "auroc_12_agreement", "delta", "ci_low", "ci_high"]), "",
          "## Leave one agent out (12 vs 12 + agreement)", "",
          rq2._md(res["leave_one_agent_out"], ["held_out", "auroc_12", "auroc_12_agreement", "delta", "ci_low", "ci_high"])]
    (HERE / "tables.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    print(f"wrote {HERE}")


if __name__ == "__main__":
    main()
