"""Leaf-aware tree (experiment for Prof. Chang): the tree is built and described level by level.

At each level, every new topic gets a one-sentence description (Qwen-14B, one draft, temperature 0) written from its two
children (paper title + abstract for papers, the child descriptions for topics). The description is embedded with the
same MPNet encoder as the papers. The next level is then matched on
    alpha * cos(description_i, description_j) + (1 - alpha) * cos(mean leaf vector_i, mean leaf vector_j)
(see treelib.blossom_tree). The final tree then goes through the normal pipeline (s04 writes the checked descriptions).
Turned on with "leaf_aware": true in the config; alpha = "leaf_alpha" (default 0.5).
"""
import os, re, time
import numpy as np
from common import CFG, D_PROC, O, log, jdump, l2n, clip_words, FAKE_EMB
from treelib import blossom_tree

WRITERS = ["writer_0", "writer_1"]           # GPUs 0 and 1; the description encoder uses another GPU
SYS = ("You write precise research-topic statements for a hierarchical map of all ICLR 2027 submissions. Each statement must be "
       "true for every input it summarizes and as specific as that allows.")
BAN = re.compile(r"^(this work|this paper|these papers|these works|both papers|both works|both inputs|the papers|papers|research|studies)\s+(on|that|about|which|in)?\s*", re.I)


def word_limit(L):
    return 35 if L <= 2 else 30 if L <= 6 else 25 if L <= 10 else 20


class Encoder:
    """MPNet sentence encoder (the same model as the paper vectors); a hashing stand-in when FAKE_EMB is set."""
    def __init__(self, dim):
        self.dim = dim
        if FAKE_EMB:
            from sklearn.feature_extraction.text import HashingVectorizer
            self.hv = HashingVectorizer(n_features=2 ** 14, alternate_sign=False, norm="l2")
            self.R = np.random.default_rng(3).normal(size=(2 ** 14, dim)).astype(np.float32)
            self.m = None
            return
        import torch
        from sentence_transformers import SentenceTransformer
        n = torch.cuda.device_count() if torch.cuda.is_available() else 0
        dev = f"cuda:{n - 1}" if n >= 3 else ("cuda" if n else "cpu")   # keep clear of the writer GPUs 0 and 1
        self.m = SentenceTransformer(CFG["encoders"][0], device=dev)
        log(f"leaf-aware: description encoder {CFG['encoders'][0]} on {dev}")

    def __call__(self, texts):
        if self.m is None:
            return l2n(np.asarray(self.hv.transform(texts) @ self.R))
        return self.m.encode(texts, batch_size=256, normalize_embeddings=True, show_progress_bar=False, convert_to_numpy=True)

    def close(self):
        if self.m is not None:
            import torch
            del self.m
            torch.cuda.empty_cache()


def clean(t, w):
    t = (t or "").strip().split("\n")[0].strip().strip('"')
    t = BAN.sub("", t).strip()
    if t:
        t = t[0].upper() + t[1:]
    words = t.split()
    return " ".join(words[:w + 5])


def build(P, X, procs, seed):
    """Returns (Hier, stats, texts) for the leaf-aware tree."""
    from llm import LLM, SM, msgs
    alpha = float(CFG.get("leaf_alpha", 0.5))
    N = len(P)
    mp = os.path.join(D_PROC, "emb_mpnet_corpus.npy")
    T0 = np.load(mp).astype(np.float32)[P.cidx.values]
    assert len(T0) == N, "paper text vectors do not match the papers"
    titles = P.paper_title.fillna("").astype(str).tolist()
    abstr = P.paper_abstract.fillna("").astype(str).tolist()
    texts = {i: f"Title: {titles[i]}\nAbstract: {clip_words(abstr[i], 120)}" for i in range(N)}
    short = {i: titles[i] for i in range(N)}
    log(f"leaf-aware tree: alpha = {alpha}, {N:,} papers, text vectors {T0.shape[1]}-d, starting {WRITERS}")
    SM.ensure(WRITERS)
    llm = LLM("leafaware", {"writer": WRITERS})
    enc = Encoder(T0.shape[1])
    t_all = time.time()

    def hook(L, made):
        t = time.time()
        w = word_limit(L)
        items = []
        for v, a, b in made:
            kind = "submissions" if (a < N and b < N) else "research topics" if (a >= N and b >= N) else "inputs"
            user = (f"Two {kind} are merged into one parent topic.\n\nInput A:\n{texts[a]}\n\nInput B:\n{texts[b]}\n\n"
                    f"Write one sentence of at most {w} words that states the research topic shared by A and B. It must be true for "
                    f"both; name the shared problem, setting, data or method family as specifically as possible; no citations, no numbers, "
                    f"and do not start with 'This work' or 'These papers'. Output only the sentence.")
            items.append((msgs(SYS, user), {"max_tokens": 80, "temperature": 0.0}))
        outs = llm.map("writer", "gen", items, f"leaf-aware level {L}")
        miss = 0
        for (v, a, b), o in zip(made, outs):
            d = clean(o[0] if o else "", w)
            if not d:                                   # no answer: fall back to the larger child's text, never stop
                miss += 1
                d = clean(short.get(a) or texts[a], w)
            texts[v] = d
            short[v] = d
        vec = enc([texts[v] for v, _, _ in made])
        log(f"  leaf-aware level {L}: {len(made):,} descriptions in {time.time() - t:.0f}s ({miss} fell back to a child text)")
        return vec

    try:
        H, stats = blossom_tree(X, k=CFG["knn"], block_max=CFG["block_max"], global_max=CFG["global_max"], seed=seed, procs=procs,
                                name="tree_leafaware", level_hook=hook, leaf_text=T0, alpha=alpha)
    finally:
        llm.close()
        enc.close()
        SM.stop_all()
    out = {int(v): texts[v] for v in range(N, H.M)}
    jdump({"alpha": alpha, "writer": CFG["models"]["writer"], "encoder": CFG["encoders"][0], "texts": out},
          os.path.join(O["tree"], "leafaware_node_texts.json"))
    log(f"leaf-aware tree built in {(time.time() - t_all) / 60:.1f} min ({H.M - N:,} topics described while building)")
    return H, stats
