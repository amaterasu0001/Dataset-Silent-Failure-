import json, html, math, sys
from pathlib import Path
R = json.load(open(r"D:/GitHub/keel_01/results/rq2/results.json", encoding="utf-8"))
SHORT = {"20250807_openhands_gpt5": "OpenHands-GPT5", "20250623_warp": "Warp", "20250519_trae": "TRAE",
         "20250611_moatless_claude-4-sonnet-20250514": "Moatless", "20251124_mini-v1.16.0_claude-opus-4-5-20251101": "mini-SWE-agent",
         "(pooled)": "৫টা মিলিয়ে"}
ORDER = ["20250807_openhands_gpt5", "20250623_warp", "20250519_trae", "20250611_moatless_claude-4-sonnet-20250514",
         "20251124_mini-v1.16.0_claude-opus-4-5-20251101"]
e = lambda s: html.escape(str(s))
f4 = lambda x: "–" if isinstance(x, float) and math.isnan(x) else f"{x:.4f}"
def table(head, rows):
    th = "".join(f"<th>{e(h)}</th>" for h in head)
    tr = "".join("<tr>" + "".join(f'<td class="{c}">{v}</td>' for v, c in r) + "</tr>" for r in rows)
    return f'<div class="tbl"><table><thead><tr>{th}</tr></thead><tbody>{tr}</tbody></table></div>'
N = lambda x: (f4(x) if isinstance(x, float) else e(x), "n")
T = lambda x: (e(x), "")
ra = {r["agent"]: r for r in R["rates_agent"]}
tot_p = sum(r["orig_pass"] for r in R["rates_agent"]); tot_s = sum(r["silent"] for r in R["rates_agent"])
agent_t = table(["Agent", "Agent ID", "Orig পাস", "Silent failure", "Rate"],
                [[T(SHORT[a]), (e(a), "id"), N(ra[a]["orig_pass"]), N(ra[a]["silent"]), N(ra[a]["rate"])] for a in ORDER] +
                [[T("মোট"), T(""), N(tot_p), N(tot_s), N(tot_s / tot_p)]])
dorder = ["<15 min fix", "15 min - 1 hour", "1-4 hours", ">4 hours"]
rd = {r["difficulty"]: r for r in R["rates_difficulty"]}
diff_t = table(["Difficulty", "Orig পাস", "Silent failure", "Rate"], [[T(d), N(rd[d]["orig_pass"]), N(rd[d]["silent"]), N(rd[d]["rate"])] for d in dorder if d in rd])
ov_t = table(["কতগুলো agent-এ silent failure", "Issue"], [[T(r["agents_with_silent_failure"]), N(r["issues"])] for r in R["issue_overlap"]])
fa = {(r["set"], r["feature"]): r for r in R["feature_auroc"]}
feats = [r["feature"] for r in R["feature_auroc"] if r["set"] == "(pooled)" and r["feature"] != "has_traj"]
sets = ["(pooled)"] + ORDER
def cell(r):
    return (f4(r["auroc"]) + ("*" if r["significant"] else ""), "n")
feat_t = table(["Signal"] + [SHORT[s] for s in sets], [[T(f)] + [cell(fa[(s, f)]) for s in sets] for f in feats])
pooled_t = table(["Signal", "AUROC", "CI low", "CI high", "Significant"],
                 [[T(f), N(fa[("(pooled)", f)]["auroc"]), N(fa[("(pooled)", f)]["ci_low"]), N(fa[("(pooled)", f)]["ci_high"]), T("yes" if fa[("(pooled)", f)]["significant"] else "no")] for f in feats])
mc = {r["set"]: r for r in R["model_cv"]}
model_t = table(["", "AUROC", "CI low", "CI high"], [[T(SHORT[s]), N(mc[s]["auroc"]), N(mc[s]["ci_low"]), N(mc[s]["ci_high"])] for s in sets])
ab_t = table(["Feature set", "AUROC", "CI low", "CI high"], [[T(r["features"]), N(r["auroc"]), N(r["ci_low"]), N(r["ci_high"])] for r in R["ablation"]])
trn = {r["held_out"]: r for r in R["transfer"]}
tr_t = table(["বাদ রাখা agent", "অন্য ৪টায় শিখে AUROC", "নিজের ডেটায় শিখে AUROC"], [[T(SHORT[a]), N(trn[a]["auroc"]), N(trn[a]["within_agent_auroc"])] for a in ORDER])
oa_t = table(["Score", "AUROC", "CI low", "CI high"], [[T(r["score"]), N(r["auroc"]), N(r["ci_low"]), N(r["ci_high"])] for r in R["orig_vs_abs"]])
rho = f4(R["orig_vs_abs"][0]["spearman_between_scores"])
vals = {"META": f'{R["n"]}টা orig-পাস patch · {R["silent"]}টা silent failure · bootstrap {R["n_boot"]} · seed {R["seed"]}',
        "AGENT_T": agent_t, "DIFF_T": diff_t, "OV_T": ov_t, "POOLED_T": pooled_t, "FEAT_T": feat_t, "MODEL_T": model_t,
        "AB_T": ab_t, "TR_T": tr_t, "OA_T": oa_t, "RHO": rho}
tpl = Path(sys.argv[1]).read_text(encoding="utf-8")
for k, v in vals.items(): tpl = tpl.replace("{{" + k + "}}", v)
assert "{{" not in tpl
Path(sys.argv[2]).write_text(tpl, encoding="utf-8"); print("ok", len(tpl))
