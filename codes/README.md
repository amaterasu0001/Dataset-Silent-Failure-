# codes: All folder-এর ফাইলগুলো যে code দিয়ে বানানো

তারিখ: ৩০ নভেম্বর ২০২৬ · `keel_01` (branch `testing`, commit a42d354-এর উপর, commit না করা বদল সহ)-এর কপি।
`keel eval` command প্রায় পুরো `keel` package-এর ওপর নির্ভর করে, তাই পুরো package রাখা হয়েছে। নিচে
শুধু এই কাজের সাথে সম্পর্কিত ফাইলগুলো চিহ্নিত।

## কোন ধাপে কোন ফাইল

| ধাপ | ফাইল | কাজ | তৈরি করে |
|---|---|---|---|
| Bug-এর তালিকা | `keel/eval/swebench.py` (`load_instances`) | Hugging Face থেকে SWE-bench Verified-এর ৫০০টা row | `1_oracle1/verified.jsonl` |
| Oracle 1: download | `keel/eval/fetch.py` | swe-bench/experiments আর S3 থেকে results.json, patch.diff, report.json, trajectory। *বদলানো:* nested trajectory, results.json না থাকলে metadata.yaml থেকে S3 path (mini-SWE-agent) | `1_oracle1/submissions/` |
| Oracle 1: label | `keel/eval/experiments_repo.py` | Submission থেকে record আর `orig` label। *বদলানো:* flat report.json (Warp) | `3_records/` |
| Signal | `keel/eval/signals_ext.py` | ১৪টা feature (diff, issue, trajectory, judge)। *বদলানো:* Warp, Moatless, mini-SWE-agent-এর trajectory পড়া | `3_records/`-এর features |
| Oracle 2 | `keel/eval/abs_labels.py` | *নতুন:* `read_verdicts()`, SWE-ABS-এর প্রকাশিত ফল থেকে `abs` label | `3_records/`-এর `labels.abs` |
| Record-এর গঠন | `keel/eval/records.py` | Label পড়া আর লেখা (`orig`, `abs`, `human`) | — |
| Silent failure analysis | `keel/eval/rq2.py` | *নতুন:* হার, feature AUROC, মডেল, ablation, transfer, orig বনাম abs | `5_silent_failure_results/` |
| Dataset | `keel/eval/release.py` | *নতুন:* patches.jsonl, agents.csv, datasheet, LICENSE, fetch_patches.py | `4_dataset/` |
| Command | `keel/eval/cli.py` | `instances`, `fetch`, `submission`, `abs-labels --verdicts`, `rq2`, `release` | — |
| সাহায্যকারী | `keel/scoring.py` (Scorer), `keel/eval/runner.py`, `keel/diffutil.py` | Logistic regression, AUROC, diff hash | — |
| Test | `tests/test_thesis.py` | উপরের সব কিছুর test (শেষের ৭টা এই কাজের জন্য নতুন)। এই folder থেকেই ৩৬টা পাস করে | — |
| Oracle 2-এর বিকল্প (Docker) | `docker/oracle2/Dockerfile`, `keel/eval/abs_docker.py` | নিজে SWE-ABS চালানোর পথ। এবার ব্যবহার হয়নি, কারণ প্রকাশিত ফল পাওয়া গেছে | — |
| Plan | `gap2-analysis-plan.md` | ফল দেখার আগে লেখা বিশ্লেষণের নিয়ম | — |

## `scripts/`: একবার চালানো ছোট script
| ফাইল | কাজ |
|---|---|
| `split_verdicts.py` | SWE-ABS-এর ফাইল থেকে ৫টা agent আলাদা করে `per_agent/*.json` আর `.csv` বানায় (`keel_01` থেকে চালাতে হয়) |
| `verify2.py` | `results/agents/*.jsonl`-এ orig পাস, abs পাস, silent failure আর trajectory গোনে |
| `s3size.py` | S3-এ প্রতিটা agent-এর ফাইলের সংখ্যা আর আকার মাপে |
| `make_rq2_simple.py` + `rq2_simple_template.html` | `results/rq2/results.json` থেকে ফলাফলের পাতা বানায় (ভেতরে `D:/GitHub/keel_01/...` path লেখা) |

## পুরো ডেটা আবার বানানোর command (`keel_01` থেকে)

```powershell
cd D:\GitHub\keel_01
.venv\Scripts\activate
keel eval instances --out results\verified.jsonl
keel eval fetch 20250807_openhands_gpt5 20250623_warp 20250519_trae 20250611_moatless_claude-4-sonnet-20250514 20251124_mini-v1.16.0_claude-opus-4-5-20251101 --instances results\verified.jsonl --out data\submissions --trajs
keel eval submission data\submissions\20250807_openhands_gpt5 data\submissions\20250623_warp data\submissions\20250519_trae data\submissions\20250611_moatless_claude-4-sonnet-20250514 data\submissions\20251124_mini-v1.16.0_claude-opus-4-5-20251101 --instances results\verified.jsonl --out-dir results\agents
Get-ChildItem results\agents\*.jsonl | ForEach-Object { keel eval abs-labels $_.FullName --verdicts data\sweabs\swe_abs_per_instance_verdicts.json }
keel eval rq2 results\agents\*.jsonl --instances results\verified.jsonl --verdicts data\sweabs\swe_abs_per_instance_verdicts.json --out-dir results\rq2
keel eval release results\agents\*.jsonl --instances results\verified.jsonl --submissions data\submissions --out release\silent-failures-v1 --license cc-by-4.0
```

এই folder শুধু কপি। কাজ করার আসল code `D:\GitHub\keel_01\keel\`-এ।
