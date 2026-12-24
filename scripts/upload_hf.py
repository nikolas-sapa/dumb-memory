#!/usr/bin/env python3
"""Upload study artifacts to the Hugging Face dataset repo. Requires a HF token
with WRITE scope: export HF_TOKEN=hf_... (Settings -> Access Tokens -> write)."""
import glob, os
from huggingface_hub import HfApi

REPO = "niksapa/dumb-memory-results"
api = HfApi(token=os.environ["HF_TOKEN"])
api.create_repo(REPO, repo_type="dataset", exist_ok=True)

files = [("paper/paper.pdf", "paper.pdf"), ("paper/paper.md", "paper.md"),
         ("PRE-REGISTRATION.md", "PRE-REGISTRATION.md"),
         ("results/DEVIATIONS.md", "results/DEVIATIONS.md"),
         ("results/COSTS.md", "results/COSTS.md"),
         ("results/SUMMARY.md", "results/SUMMARY.md"),
         ("results/reviews/hostile_review.md", "reviews/hostile_review.md"),
         ("results/reviews/stats_verification.md", "reviews/stats_verification.md")]
files += [(f, f"results/{os.path.basename(f)}") for f in glob.glob("results/final_*.jsonl")]
files += [(f, f"figs/{os.path.basename(f)}") for f in glob.glob("paper/figs/*.png")]
for src, dst in files:
    api.upload_file(path_or_fileobj=src, path_in_repo=dst, repo_id=REPO, repo_type="dataset")
    print("uploaded", dst)
print("done: https://huggingface.co/datasets/" + REPO)
