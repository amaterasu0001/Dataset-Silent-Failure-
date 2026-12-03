"""Write train_data.csv: one row per orig-passing patch with every feature and the label (for Colab).

    python 5_silent_failure_results/export_train_data.py      (from the repo root)

Builds the agreement features itself (from agreement.py), so nothing else has to run first.
"""

import csv
import glob
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(ROOT / "codes"))
sys.path.insert(0, str(HERE))
from agreement import AGREE, add_agreement  # noqa: E402
from keel.eval import records as rec_io  # noqa: E402
from keel.eval import rq2  # noqa: E402

recs = []
for p in sorted(glob.glob(str(ROOT / "3_records" / "*.jsonl"))):
    recs += rec_io.load(p)
instances = {}
for line in open(ROOT / "1_oracle1" / "verified.jsonl", encoding="utf-8"):
    r = json.loads(line)
    instances[r["instance_id"]] = r
add_agreement(recs)

rows = []
for x in rq2.rq2_rows(rq2.patch_rows(recs, instances)):
    f = x["features"]
    rows.append({"agent": x["agent"], "issue": x["issue"], "repo": x["repo"], "difficulty": x["difficulty"],
                 **{k: f[k] for k in rq2.FEATURES}, **{k: round(f[k], 4) for k in AGREE},
                 "silent_failure": int(x["silent"])})

with open(HERE / "train_data.csv", "w", newline="", encoding="utf-8") as fh:
    w = csv.DictWriter(fh, fieldnames=list(rows[0]))
    w.writeheader()
    w.writerows(rows)
print(f"wrote {len(rows)} rows, {sum(r['silent_failure'] for r in rows)} silent failures -> {HERE / 'train_data.csv'}")
