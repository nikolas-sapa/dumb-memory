"""Embedding prepass: embed all dev+final question stores, sharded for parallel runs."""
import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from src.dumbmemory import arms as am
import numpy as np

shard = int(sys.argv[1])   # 0,1,2
root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(root)
splits = json.load(open("splits.json"))
dev_order = sorted(splits["dev"], key=lambda q: __import__("hashlib").sha256(("dumb-memory-v1" + q).encode()).hexdigest())
fin_order = sorted(splits["final"], key=lambda q: __import__("hashlib").sha256(("dumb-memory-v1" + q).encode()).hexdigest())
work = ([("dev", q) for q in dev_order[:50]] +
        [("final", q) for q in fin_order[:100]])
os.makedirs("stores/_veccache", exist_ok=True)
ingest = []
my_work = [w for i, w in enumerate(work) if i % 3 == shard]
for split, qid in my_work:
    cp, vp = am._vec_cache_paths("stores/_veccache", qid)
    if os.path.exists(cp) and os.path.exists(vp):
        continue
    turns = am._load_turns(os.path.join("stores", split, qid))
    chunks = am._chunks(turns)
    vecs = []
    for i in range(0, len(chunks), 256):
        batch = [c["text"] for c in chunks[i:i + 64]]
        vecs.extend(am._ollama_embed(batch))
        ingest.append({"qid": qid, "tokens": sum(am._tokens(b) for b in batch)})
    with open(vp, "wb") as f:
        np.save(f, np.array(vecs, dtype=np.float32))
    json.dump(chunks, open(cp, "w"))
    print(f"[shard{shard}] {split} {qid} {len(chunks)} chunks", flush=True)
json.dump(ingest, open(f"results/ingest_prepass_{shard}.json", "w"))
print(f"[shard{shard}] DONE", flush=True)
