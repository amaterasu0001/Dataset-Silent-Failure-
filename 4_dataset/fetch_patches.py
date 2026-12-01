"""Download the patches (and optionally trajectories) listed in patches.jsonl.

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
