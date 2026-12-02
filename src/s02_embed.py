"""Stage 2: semantic embeddings (two encoders + one independent encoder for robustness) and the keyword channel."""
import os, re
import numpy as np
import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer, ENGLISH_STOP_WORDS
from sklearn.decomposition import TruncatedSVD
from common import PROJ, CFG, SEED, D_PROC, log, jdump, l2n, res_update, FAKE_EMB

STOP = set(ENGLISH_STOP_WORDS) | {"paper", "propose", "proposed", "method", "methods", "approach", "results", "show", "novel", "new", "work",
                                  "based", "using", "use", "model", "models", "learning", "task", "tasks", "performance", "existing", "however",
                                  "demonstrate", "experiments", "framework", "significantly", "state", "art", "achieve", "achieves", "large"}
TOK = re.compile(r"[a-z][a-z0-9\-]+")


def analyzer(doc):
    w = TOK.findall(doc.lower())
    out, run = [], []
    for x in w + ["."]:
        if x in STOP or x == "." or len(x) < 3:
            for n in (1, 2, 3):
                out += [" ".join(run[i:i + n]) for i in range(len(run) - n + 1)]
            run = []
        else:
            run.append(x)
    return out


def encode(name, texts):
    if FAKE_EMB:
        rng = np.random.default_rng(abs(hash(name)) % 2**32)
        # fake embeddings that keep word-overlap structure: random projection of hashed bag of words
        from sklearn.feature_extraction.text import HashingVectorizer
        X = HashingVectorizer(n_features=2**14, alternate_sign=False, norm="l2").transform(texts)
        Wp = rng.normal(size=(2**14, 128)).astype(np.float32)
        return l2n(np.asarray(X @ Wp))
    import torch
    from sentence_transformers import SentenceTransformer
    m = SentenceTransformer(name, device="cuda" if torch.cuda.is_available() else "cpu")
    E = m.encode(texts, batch_size=128, normalize_embeddings=True, show_progress_bar=False, convert_to_numpy=True)
    del m
    torch.cuda.empty_cache()
    return E.astype(np.float32)


def fetch(name):
    if FAKE_EMB:
        return True
    try:
        from huggingface_hub import snapshot_download
        snapshot_download(name, allow_patterns=["*.json", "*.safetensors", "*.bin", "*.txt", "tokenizer*", "*.model"])
        return True
    except Exception as e:
        log(f"could not fetch {name}: {e}")
        return False


def main():
    corpus = pd.read_parquet(os.path.join(D_PROC, "corpus_all.parquet"))
    P = pd.read_parquet(os.path.join(D_PROC, "papers.parquet"))
    texts = corpus.text.tolist()
    log(f"encoding {len(texts):,} submissions")
    embs = {}
    for e in CFG["encoders"]:
        fetch(e)
        embs[e] = encode(e, texts)
        log(f"  {e}: {embs[e].shape}")
    # semantic channel: mean-centred, re-normalised, concatenated encoders (removes the shared 'all ML papers' direction)
    S = l2n(np.hstack([l2n(v - v.mean(0)) for v in embs.values()]))
    np.save(os.path.join(D_PROC, "emb_semantic_corpus.npy"), S.astype(np.float16))
    np.save(os.path.join(D_PROC, "emb_mpnet_corpus.npy"), embs[CFG["encoders"][0]].astype(np.float16))

    alt_used = None
    for name in [CFG["alt_encoder"], CFG["alt_encoder_fallback"]]:
        try:
            if fetch(name):
                A = encode(name, texts)
                np.save(os.path.join(D_PROC, "emb_alt_corpus.npy"), l2n(A - A.mean(0)).astype(np.float16))
                alt_used = name
                log(f"  independent encoder {name}: {A.shape}")
                break
        except Exception as ex:
            log(f"  independent encoder {name} failed: {ex}")

    # keyword channel: phrase TF-IDF fitted on every submission, compressed with LSA
    tfv = TfidfVectorizer(analyzer=analyzer, min_df=CFG["kw_min_df"], max_df=0.3, sublinear_tf=True, dtype=np.float32)
    Xk = tfv.fit_transform(texts)
    voc = np.array(tfv.get_feature_names_out())
    ncomp = int(min(384, Xk.shape[1] - 1, Xk.shape[0] - 1))
    svd = TruncatedSVD(n_components=ncomp, random_state=SEED)
    K = l2n(svd.fit_transform(Xk))
    log(f"keyword vocabulary {len(voc):,} phrases from {len(texts):,} submissions; LSA {ncomp} dims, explained variance {svd.explained_variance_ratio_.sum():.3f}")
    np.save(os.path.join(D_PROC, "emb_keyword_corpus.npy"), K.astype(np.float16))
    import scipy.sparse as sp
    sp.save_npz(os.path.join(D_PROC, "tfidf_corpus.npz"), Xk.tocsr())
    np.save(os.path.join(D_PROC, "tfidf_vocab.npy"), voc)

    w = CFG["w_sem"]
    H = l2n(np.hstack([np.sqrt(w) * S, np.sqrt(1 - w) * K]))
    np.save(os.path.join(D_PROC, "emb_hybrid_corpus.npy"), H.astype(np.float16))
    info = {"encoders": CFG["encoders"], "independent_encoder": alt_used, "keyword_vocab": int(len(voc)), "keyword_lsa_dims": ncomp,
            "keyword_lsa_explained": float(svd.explained_variance_ratio_.sum()), "w_sem": w, "n_corpus": len(texts), "n_papers": len(P)}
    jdump(info, os.path.join(D_PROC, "embedding_info.json"))
    res_update("embeddings", info)


if __name__ == "__main__":
    main()
