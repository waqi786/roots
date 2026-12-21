"""ROOTS Hype Trend - step 2. Encode every text with all-mpnet-base-v2 (same model and text format as ROOTS-Shift), in resumable chunks."""
import os, json, gzip, sys, time
import numpy as np, pandas as pd, torch
torch.set_num_threads(int(os.environ.get("THREADS", os.cpu_count() or 2)))
from sentence_transformers import SentenceTransformer

REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
OUT = os.path.join(REPO, "cache", "hype", "emb")
os.makedirs(OUT, exist_ok=True)
a = json.load(gzip.open(os.path.join(REPO, "viewer", "data", "atlas_level_aware.json.gz")))
N = a["meta"]["n_papers"]
lev = np.array(a["lev"])
L1 = np.where(lev == 1)[0]
sent = [a["text"][i].split("\n\nSubtopics:")[0].strip() or "research" for i in L1]
p27 = [f"{a['label'][i].strip()}. {a['text'][i].strip()}" for i in range(N)]
old = pd.read_csv(os.path.join(REPO, "data", "raw", "iclr_2023_2026_papers.csv"), dtype=str, keep_default_na=False)
old = old[old.decision.isin(["accept", "reject"])].reset_index(drop=True)
# same text as the ICLR 2027 papers in the ROOTS atlas: abstract cut at 650 characters (src/s13_atlas.py)
cut = lambda t: t if len(t) <= 650 else t[:650].rsplit(" ", 1)[0] + " ... (full abstract on OpenReview)"
pold = (old.title.str.strip() + ". " + old.abstract.str.strip().map(cut)).tolist()
old[["year", "id"]].to_csv(f"{OUT}/old_index.csv", index=False)
np.save(f"{OUT}/L1_ids.npy", L1)

m = SentenceTransformer("sentence-transformers/all-mpnet-base-v2", device="cpu")
CH = 2000
for name, texts in (("sent", sent), ("p27", p27), ("old", pold)):
    for s in range(0, len(texts), CH):
        f = f"{OUT}/{name}_{s // CH:04d}.npy"
        if os.path.exists(f):
            continue
        t = time.time()
        E = m.encode(texts[s:s + CH], batch_size=32, normalize_embeddings=True, convert_to_numpy=True).astype(np.float32)
        np.save(f + ".tmp.npy", E); os.replace(f + ".tmp.npy", f)
        print(f"{name} {s + len(E)}/{len(texts)} {time.time() - t:.0f}s", flush=True)
print("ALL DONE", flush=True)
