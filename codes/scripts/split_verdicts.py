import csv, collections, hashlib, json, sys
from pathlib import Path
src = Path("data/sweabs/swe_abs_per_instance_verdicts.json")
out = Path("data/sweabs/per_agent")
out.mkdir(parents=True, exist_ok=True)
AGENTS = ["20250807_openhands_gpt5", "20250623_warp", "20250519_trae",
          "20250611_moatless_claude-4-sonnet-20250514", "20251124_mini-v1.16.0_claude-opus-4-5-20251101"]
data = json.loads(src.read_text(encoding="utf-8"))
sha = hashlib.sha256(src.read_bytes()).hexdigest()
fields = ["agent_id", "agent_name", "instance_id", "original_tests_passed", "swe_abs_tests_passed",
          "re_evaluation_status", "source_category"]
for a in AGENTS:
    rows = sorted((r for r in data["records"] if r["agent_id"] == a), key=lambda r: r["instance_id"])
    st = collections.Counter(r["re_evaluation_status"] for r in rows)
    meta = {"dataset": data["metadata"].get("dataset"), "agent_id": a, "instance_count": len(rows),
            "status_counts": dict(st),
            "original_tests_passed": sum(1 for r in rows if r["original_tests_passed"]),
            "source_file": "swe_abs_per_instance_verdicts.json", "source_sha256": sha,
            "source_url": "https://github.com/OpenAgentEval/SWE-ABS/blob/main/data/swe_abs_per_instance_verdicts.json",
            "field_notes": data["metadata"].get("field_notes")}
    (out / f"{a}.json").write_text(json.dumps({"metadata": meta, "records": rows}, indent=1, ensure_ascii=False),
                                   encoding="utf-8")
    with open(out / f"{a}.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        for r in rows:
            w.writerow({k: ("" if r.get(k) is None else str(r.get(k)).lower() if isinstance(r.get(k), bool) else r.get(k))
                        for k in fields})
    print(a, len(rows), dict(st), "orig_pass", meta["original_tests_passed"])
