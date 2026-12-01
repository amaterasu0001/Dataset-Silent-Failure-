"""Gap 2 / RQ2: which inexpensive signals separate potential silent failures (see docs/gap2-analysis-plan.md).

A potential silent failure is a patch that passes the original SWE-bench tests (`orig` = correct) but fails
the SWE-ABS strengthened tests (`abs` = wrong). Negatives are patches that pass both. Everything else is
left out. The five agents' patches for one issue are correlated, so every interval resamples issues.

Only numpy is needed; the model is Keel's own L2 logistic regression (`keel.scoring.Scorer`).
"""

from __future__ import annotations

import csv
import json
import math
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np

from ..scoring import Scorer
from .records import label as rec_label

GROUPS = {
    "diff": ["log_diff_size", "n_files", "n_hunks", "touches_tests"],
    "issue": ["issue_token_overlap", "issue_file_mention", "issue_identifier_hits"],
    "trajectory": ["has_traj", "traj_log_steps", "traj_test_runs", "traj_log_files_viewed", "traj_edit_steps"],
}
FEATURES = [f for g in GROUPS.values() for f in g]
POOLED = "(pooled)"


# --- data ------------------------------------------------------------------------------------------

def patch_rows(records: list[dict], instances: dict[str, dict] | None = None) -> list[dict]:
    """One row per non-gated candidate with both labels: agent, issue, repo, difficulty, labels, features."""
    instances = instances or {}
    rows = []
    for r in records:
        inst = instances.get(r["task_id"], {})
        for c in r["candidates"]:
            orig, ab = rec_label(c, "orig"), rec_label(c, "abs")
            rows.append({"agent": r.get("submission") or c.get("generator"), "issue": r["task_id"],
                         "repo": inst.get("repo") or r["task_id"].split("__")[0],
                         "difficulty": inst.get("difficulty") or "unknown",
                         "gated": bool(c["gates"]), "orig_wrong": orig, "abs_wrong": ab,
                         "features": c["features"]})
    return rows


def rq2_rows(rows: list[dict]) -> list[dict]:
    """Orig-passing, non-gated, abs-labelled patches, with `silent` = abs fails."""
    out = []
    for x in rows:
        if x["gated"] or x["orig_wrong"] is not False or x["abs_wrong"] is None:
            continue
        out.append({**x, "silent": bool(x["abs_wrong"])})
    return out


# --- statistics ------------------------------------------------------------------------------------

def auroc(scores, labels) -> float:
    """Mann–Whitney AUROC (ties count half): P(score of a positive > score of a negative)."""
    s = np.asarray(scores, dtype=float)
    y = np.asarray(labels, dtype=bool)
    n1, n0 = int(y.sum()), int((~y).sum())
    if n1 == 0 or n0 == 0:
        return float("nan")
    order = np.argsort(s, kind="mergesort")
    ranks = np.empty(len(s), dtype=float)
    ss = s[order]
    i = 0
    while i < len(ss):  # average ranks over ties
        j = i
        while j + 1 < len(ss) and ss[j + 1] == ss[i]:
            j += 1
        ranks[order[i:j + 1]] = (i + j) / 2.0 + 1.0
        i = j + 1
    return float((ranks[y].sum() - n1 * (n1 + 1) / 2.0) / (n1 * n0))


def issue_bootstrap(issues: list[str], stat, n_boot: int = 1000, seed: int = 0) -> list[float]:
    """`stat(index_array)` on `n_boot` resamples of whole issues (cluster bootstrap)."""
    rng = np.random.default_rng(seed)
    by_issue = defaultdict(list)
    for i, iss in enumerate(issues):
        by_issue[iss].append(i)
    groups = [np.array(v) for v in by_issue.values()]
    out = []
    for _ in range(n_boot):
        pick = rng.integers(0, len(groups), len(groups))
        idx = np.concatenate([groups[k] for k in pick])
        v = stat(idx)
        if not math.isnan(v):
            out.append(v)
    return out


def ci_and_p(point: float, boots: list[float], null: float = 0.5) -> tuple[float, float, float]:
    """95% percentile CI, and a two-sided p-value against `null` from the bootstrap standard error
    (z = (point - null) / SE). A count-based bootstrap p cannot go below 1/(B+1), which would make a
    Benjamini–Hochberg correction over many tests unreachable; the normal approximation does not."""
    if not boots or math.isnan(point):
        return float("nan"), float("nan"), float("nan")
    b = np.sort(np.asarray(boots))
    lo, hi = float(np.quantile(b, 0.025)), float(np.quantile(b, 0.975))
    se = float(b.std(ddof=1)) if len(b) > 1 else 0.0
    if se <= 0:
        return lo, hi, (0.0 if point != null else 1.0)
    z = abs(point - null) / se
    return lo, hi, float(math.erfc(z / math.sqrt(2.0)))


def benjamini_hochberg(ps: list[float]) -> list[float]:
    """BH-adjusted q-values (NaN stays NaN)."""
    idx = [i for i, p in enumerate(ps) if not math.isnan(p)]
    q = [float("nan")] * len(ps)
    m = len(idx)
    prev = 1.0
    for rank, i in reversed(list(enumerate(sorted(idx, key=lambda k: ps[k]), start=1))):
        prev = min(prev, ps[i] * m / rank)
        q[i] = prev
    return q


def _matrix(rows: list[dict], feats: list[str]) -> list[dict]:
    return [{f: float(x["features"].get(f, 0.0)) for f in feats} | x.get("extra", {}) for x in rows]


def group_folds(issues: list[str], k: int = 5, seed: int = 0) -> list[int]:
    """Fold id per row; all rows of one issue share a fold."""
    uniq = sorted(set(issues))
    rng = np.random.default_rng(seed)
    rng.shuffle(uniq)
    fold_of = {iss: i % k for i, iss in enumerate(uniq)}
    return [fold_of[i] for i in issues]


def cv_scores(rows: list[dict], feats: list[str], target: str = "silent", k: int = 5, seed: int = 0,
              train_rows: list[dict] | None = None, train_target: str | None = None) -> list[float]:
    """Out-of-fold P(target) for `rows`, folds by issue. With `train_rows`, each fold is trained on the
    train rows whose issue is NOT in that fold (lets the training set differ from the evaluated set)."""
    folds = group_folds([x["issue"] for x in rows], k, seed)
    issue_fold = {x["issue"]: f for x, f in zip(rows, folds)}
    train_rows = train_rows if train_rows is not None else rows
    train_target = train_target or target
    out = [float("nan")] * len(rows)
    for f in range(k):
        tr = [x for x in train_rows if issue_fold.get(x["issue"], -1) != f]
        te = [i for i, ff in enumerate(folds) if ff == f]
        if not te or not tr:
            continue
        names = feats + sorted({key for x in tr for key in x.get("extra", {})})
        sc = Scorer(feature_names=names, weights=[0.0] * len(names), means=[0.0] * len(names),
                    stds=[1.0] * len(names))
        sc.fit(_matrix(tr, feats), [0 if x[train_target] else 1 for x in tr])  # Scorer: y=1 means "correct"
        X = _matrix([rows[i] for i in te], feats)
        for i, s in zip(te, sc.score_many(X, [False] * len(X))):
            out[i] = s  # 1 - P(correct) = P(target)
    return out


def _with_confounders(rows: list[dict]) -> list[dict]:
    return [{**x, "extra": {f"repo={x['repo']}": 1.0, f"difficulty={x['difficulty']}": 1.0}} for x in rows]


def _auc_with_ci(rows: list[dict], scores: list[float], n_boot: int, seed: int) -> dict:
    y = np.array([x["silent"] for x in rows])
    s = np.array(scores)
    ok = ~np.isnan(s)
    point = auroc(s[ok], y[ok])
    boots = issue_bootstrap([x["issue"] for x, k in zip(rows, ok) if k],
                            lambda idx: auroc(s[ok][idx], y[ok][idx]), n_boot, seed)
    lo, hi, _ = ci_and_p(point, boots)
    return {"auroc": point, "ci_low": lo, "ci_high": hi, "n": int(ok.sum()), "positives": int(y[ok].sum())}


# --- analyses --------------------------------------------------------------------------------------

def rates(rows: list[dict], key: str) -> list[dict]:
    acc = defaultdict(lambda: [0, 0])
    for x in rows:
        acc[x[key]][0] += x["silent"]
        acc[x[key]][1] += 1
    out = [{key: k, "orig_pass": n, "silent": s, "rate": s / n if n else float("nan")}
           for k, (s, n) in acc.items()]
    return sorted(out, key=lambda r: (-r["orig_pass"], str(r[key])))


def issue_overlap(rows: list[dict]) -> list[dict]:
    """How many agents produce a silent failure per issue (issues with at least one orig-passing patch)."""
    per = defaultdict(lambda: [0, 0])
    for x in rows:
        per[x["issue"]][0] += x["silent"]
        per[x["issue"]][1] += 1
    dist = Counter(s for s, _ in per.values())
    all_silent = sum(1 for s, n in per.values() if s == n and n > 0)
    out = [{"agents_with_silent_failure": k, "issues": dist[k]} for k in sorted(dist)]
    out.append({"agents_with_silent_failure": "all orig-passing agents", "issues": all_silent})
    return out


def sweabs_rates(verdicts_path: str | Path, instances: dict[str, dict] | None = None) -> dict:
    """Silent-failure rate (failed / (passed + failed)) per agent and per repo over all agents in the file."""
    data = json.loads(Path(verdicts_path).read_text(encoding="utf-8"))
    rows = data["records"] if isinstance(data, dict) else data
    instances = instances or {}
    by_agent, by_repo = defaultdict(lambda: [0, 0]), defaultdict(lambda: [0, 0])
    for r in rows:
        st = r.get("re_evaluation_status")
        if st not in ("passed", "failed"):
            continue
        f = st == "failed"
        repo = instances.get(r["instance_id"], {}).get("repo") or r["instance_id"].split("__")[0]
        for d, k in ((by_agent, r["agent_id"]), (by_repo, repo)):
            d[k][0] += f
            d[k][1] += 1
    mk = lambda d, name: sorted(({name: k, "evaluated": n, "failed": s, "rate": s / n}  # noqa: E731
                                 for k, (s, n) in d.items()), key=lambda r: -r["rate"])
    tot_f = sum(s for s, _ in by_agent.values())
    tot_n = sum(n for _, n in by_agent.values())
    return {"agents": mk(by_agent, "agent"), "repos": mk(by_repo, "repo"),
            "overall": {"agents": len(by_agent), "evaluated": tot_n, "failed": tot_f, "rate": tot_f / tot_n}}


def feature_auroc(rows: list[dict], n_boot: int = 1000, seed: int = 0) -> list[dict]:
    sets = [(POOLED, rows)] + [(a, [x for x in rows if x["agent"] == a]) for a in sorted({x["agent"] for x in rows})]
    out = []
    for name, rs in sets:
        y = np.array([x["silent"] for x in rs])
        issues = [x["issue"] for x in rs]
        for g, feats in GROUPS.items():
            for f in feats:
                v = np.array([float(x["features"].get(f, 0.0)) for x in rs])
                point = auroc(v, y)
                boots = issue_bootstrap(issues, lambda idx: auroc(v[idx], y[idx]), n_boot, seed)
                lo, hi, p = ci_and_p(point, boots)
                pos, neg = v[y], v[~y]
                out.append({"set": name, "group": g, "feature": f, "auroc": point, "ci_low": lo, "ci_high": hi,
                            "p": p, "mean_silent": float(pos.mean()) if len(pos) else float("nan"),
                            "mean_passing": float(neg.mean()) if len(neg) else float("nan"),
                            "n_silent": int(y.sum()), "n_passing": int((~y).sum())})
    for r, q in zip(out, benjamini_hochberg([r["p"] for r in out])):
        r["q_bh"] = q
        r["significant"] = bool(q <= 0.05) if not math.isnan(q) else False
    return out


def model_cv(rows: list[dict], n_boot: int = 1000, seed: int = 0) -> list[dict]:
    out = []
    sets = [(POOLED, rows)] + [(a, [x for x in rows if x["agent"] == a]) for a in sorted({x["agent"] for x in rows})]
    for name, rs in sets:
        out.append({"set": name, "features": "all 12", **_auc_with_ci(rs, cv_scores(rs, FEATURES, seed=seed), n_boot, seed)})
    return out


def ablation(rows: list[dict], n_boot: int = 1000, seed: int = 0) -> list[dict]:
    out = []
    for name, feats in list(GROUPS.items()) + [("all", FEATURES)]:
        out.append({"features": name, **_auc_with_ci(rows, cv_scores(rows, feats, seed=seed), n_boot, seed)})
    conf = _with_confounders(rows)
    out.append({"features": "repo + difficulty only", **_auc_with_ci(conf, cv_scores(conf, [], seed=seed), n_boot, seed)})
    out.append({"features": "all + repo + difficulty", **_auc_with_ci(conf, cv_scores(conf, FEATURES, seed=seed),
                                                                       n_boot, seed)})
    return out


def transfer(rows: list[dict], n_boot: int = 1000, seed: int = 0) -> list[dict]:
    """Leave one agent out: fit on the other agents, score the held-out agent."""
    out = []
    for a in sorted({x["agent"] for x in rows}):
        tr = [x for x in rows if x["agent"] != a]
        te = [x for x in rows if x["agent"] == a]
        names = list(FEATURES)
        sc = Scorer(feature_names=names, weights=[0.0] * len(names), means=[0.0] * len(names), stds=[1.0] * len(names))
        sc.fit(_matrix(tr, names), [0 if x["silent"] else 1 for x in tr])
        X = _matrix(te, names)
        s = sc.score_many(X, [False] * len(X))
        within = cv_scores(te, FEATURES, seed=seed)
        out.append({"held_out": a, "train_n": len(tr), **_auc_with_ci(te, s, n_boot, seed),
                    "within_agent_auroc": _auc_with_ci(te, within, 0, seed)["auroc"]})
    return out


def orig_vs_abs(all_rows: list[dict], rows: list[dict], n_boot: int = 1000, seed: int = 0) -> list[dict]:
    """RQ2b: a score trained on orig labels (all non-gated patches) vs on abs labels, judged on how well it
    ranks silent failures among orig-passing patches. Folds by issue, so no issue is both trained and scored."""
    train = [{**x, "orig_t": bool(x["orig_wrong"]), "abs_t": bool(x["abs_wrong"])}
             for x in all_rows if not x["gated"] and x["orig_wrong"] is not None and x["abs_wrong"] is not None]
    out, scores = [], {}
    for name, t in (("trained on orig labels", "orig_t"), ("trained on abs labels", "abs_t")):
        s = cv_scores(rows, FEATURES, seed=seed, train_rows=train, train_target=t)
        scores[name] = s
        out.append({"score": name, "train_n": len(train), **_auc_with_ci(rows, s, n_boot, seed)})
    a, b = (np.array(v) for v in scores.values())
    ok = ~(np.isnan(a) | np.isnan(b))
    rho = float(np.corrcoef(_rank(a[ok]), _rank(b[ok]))[0, 1]) if ok.sum() > 2 else float("nan")
    for r in out:
        r["spearman_between_scores"] = rho
    return out


def _rank(v: np.ndarray) -> np.ndarray:
    return np.argsort(np.argsort(v, kind="mergesort"), kind="mergesort").astype(float)


# --- output ----------------------------------------------------------------------------------------

def _csv(path: Path, rows: list[dict]) -> None:
    if not rows:
        path.write_text("", encoding="utf-8")
        return
    keys = list(dict.fromkeys(k for r in rows for k in r))
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=keys)
        w.writeheader()
        for r in rows:
            w.writerow({k: (f"{v:.4f}" if isinstance(v, float) else v) for k, v in r.items()})


def bar_chart(items: list[tuple[str, float, float | None, float | None]], title: str, xlabel: str,
              ref: float | None = None, xmax: float = 1.0) -> str:
    """Horizontal bars with optional CI whiskers: items = [(label, value, lo, hi)]."""
    h, top, left, right, row = 22 * len(items) + 70, 40, 300, 40, 22
    w = 760
    sx = lambda v: left + (w - left - right) * max(0.0, min(v, xmax)) / xmax  # noqa: E731
    parts = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" font-family="sans-serif" font-size="12">',
             '<rect width="100%" height="100%" fill="#ffffff"/>',
             f'<text x="{w / 2}" y="20" text-anchor="middle" font-size="14" fill="#14232a">{title}</text>']
    for k in range(6):
        v = xmax * k / 5
        parts.append(f'<line x1="{sx(v):.1f}" y1="{top - 6}" x2="{sx(v):.1f}" y2="{top + row * len(items)}" stroke="#e3e9ec"/>'
                     f'<text x="{sx(v):.1f}" y="{top + row * len(items) + 16}" text-anchor="middle" fill="#566a72">{v:.2f}</text>')
    if ref is not None:
        parts.append(f'<line x1="{sx(ref):.1f}" y1="{top - 6}" x2="{sx(ref):.1f}" y2="{top + row * len(items)}" '
                     'stroke="#a93a2e" stroke-dasharray="4 3"/>')
    for i, (lab, v, lo, hi) in enumerate(items):
        y = top + i * row
        parts.append(f'<text x="{left - 8}" y="{y + 14}" text-anchor="end" fill="#14232a">{lab}</text>')
        if not math.isnan(v):
            parts.append(f'<rect x="{sx(0):.1f}" y="{y + 4}" width="{sx(v) - sx(0):.1f}" height="13" fill="#0d7c86"/>')
        if lo is not None and hi is not None and not math.isnan(lo):
            parts.append(f'<line x1="{sx(lo):.1f}" y1="{y + 10}" x2="{sx(hi):.1f}" y2="{y + 10}" stroke="#14232a" stroke-width="1.5"/>')
    parts.append(f'<text x="{(left + w - right) / 2}" y="{h - 8}" text-anchor="middle" fill="#566a72">{xlabel}</text></svg>')
    return "\n".join(parts)


def _md(rows: list[dict], cols: list[str]) -> str:
    fmt = lambda v: f"{v:.3f}" if isinstance(v, float) and not math.isnan(v) else ("–" if isinstance(v, float) else str(v))  # noqa: E731
    return "\n".join(["| " + " | ".join(cols) + " |", "|" + "---|" * len(cols)] +
                     ["| " + " | ".join(fmt(r.get(c, "")) for c in cols) + " |" for r in rows])


def run(records: list[dict], instances: dict[str, dict], out_dir: str | Path, verdicts: str | Path | None = None,
        n_boot: int = 1000, seed: int = 0, log=print) -> dict:
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    all_rows = patch_rows(records, instances)
    rows = rq2_rows(all_rows)
    log(f"rq2: {len(rows)} orig-passing patches, {sum(x['silent'] for x in rows)} potential silent failures, "
        f"{len({x['issue'] for x in rows})} issues, {len({x['agent'] for x in rows})} agents")
    res = {"n": len(rows), "silent": sum(x["silent"] for x in rows), "seed": seed, "n_boot": n_boot,
           "rates_agent": rates(rows, "agent"), "rates_repo": rates(rows, "repo"),
           "rates_difficulty": rates(rows, "difficulty"), "issue_overlap": issue_overlap(rows)}
    if verdicts:
        res["sweabs"] = sweabs_rates(verdicts, instances)
    log("rq2: feature AUROC ...")
    res["feature_auroc"] = feature_auroc(rows, n_boot, seed)
    log("rq2: models ...")
    res["model_cv"] = model_cv(rows, n_boot, seed)
    res["ablation"] = ablation(rows, n_boot, seed)
    res["transfer"] = transfer(rows, n_boot, seed)
    res["orig_vs_abs"] = orig_vs_abs(all_rows, rows, n_boot, seed)

    for name in ("rates_agent", "rates_repo", "rates_difficulty", "issue_overlap", "feature_auroc", "model_cv",
                 "ablation", "transfer", "orig_vs_abs"):
        _csv(out / f"{name}.csv", res[name])
    if verdicts:
        _csv(out / "sweabs39_agents.csv", res["sweabs"]["agents"])
        _csv(out / "sweabs39_repos.csv", res["sweabs"]["repos"])
    (out / "results.json").write_text(json.dumps(res, indent=1), encoding="utf-8")

    pooled = [r for r in res["feature_auroc"] if r["set"] == POOLED]
    (out / "feature_auroc.svg").write_text(bar_chart(
        [(r["feature"], r["auroc"], r["ci_low"], r["ci_high"]) for r in pooled],
        "Single-feature AUROC for potential silent failures (pooled, 95% issue-bootstrap CI)", "AUROC", ref=0.5),
        encoding="utf-8")
    ra = res["rates_agent"]
    (out / "silent_rate.svg").write_text(bar_chart(
        [(r["agent"][:40], r["rate"], None, None) for r in ra], "Potential silent-failure rate among orig-passing patches",
        "rate", xmax=0.4), encoding="utf-8")
    (out / "ablation.svg").write_text(bar_chart(
        [(r["features"], r["auroc"], r["ci_low"], r["ci_high"]) for r in res["ablation"]],
        "Cross-validated model AUROC by feature set (pooled)", "AUROC", ref=0.5), encoding="utf-8")

    md = ["# RQ2: signals for potential silent failures", "",
          f"{res['n']} orig-passing patches from {len(ra)} agents, {res['silent']} potential silent failures "
          f"(orig passes, SWE-ABS fails). Intervals resample issues ({n_boot} resamples, seed {seed}). "
          "Plan: docs/gap2-analysis-plan.md.", "", "## Rates per agent", "",
          _md(ra, ["agent", "orig_pass", "silent", "rate"]), "", "## Rates per difficulty", "",
          _md(res["rates_difficulty"], ["difficulty", "orig_pass", "silent", "rate"]), "",
          "## Issues by number of agents with a silent failure", "",
          _md(res["issue_overlap"], ["agents_with_silent_failure", "issues"])]
    if verdicts:
        o = res["sweabs"]["overall"]
        md += ["", f"All {o['agents']} SWE-ABS agents: {o['failed']} of {o['evaluated']} re-evaluated patches fail "
               f"the strengthened tests ({o['rate']:.1%})."]
    md += ["", "## Single features (pooled)", "",
           _md(pooled, ["group", "feature", "auroc", "ci_low", "ci_high", "q_bh", "mean_silent", "mean_passing"]),
           "", "## Model (all 12 features, 5-fold CV by issue)", "",
           _md(res["model_cv"], ["set", "auroc", "ci_low", "ci_high", "n", "positives"]),
           "", "## Ablation (pooled)", "", _md(res["ablation"], ["features", "auroc", "ci_low", "ci_high"]),
           "", "## Leave one agent out", "",
           _md(res["transfer"], ["held_out", "auroc", "ci_low", "ci_high", "within_agent_auroc"]),
           "", "## Score trained on orig vs abs labels", "",
           _md(res["orig_vs_abs"], ["score", "auroc", "ci_low", "ci_high", "spearman_between_scores"])]
    (out / "README.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    log(f"rq2: wrote {out}")
    return res
