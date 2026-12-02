"""Stage 1: load the complete ICLR 2027 OpenReview export and build clean paper, review and discussion tables."""
import os, re
import numpy as np
import pandas as pd
from common import PROJ, CFG, SEED, D_PROC, log, jdump, res_update, clean_ws

SCORES = ["rating", "confidence", "soundness", "presentation", "informativeness"]


def to_time(s):
    s = pd.Series(s)
    num = pd.to_numeric(s, errors="coerce")
    if num.notna().mean() > 0.5:
        return pd.to_datetime(num, unit="ms", errors="coerce", utc=True)
    return pd.to_datetime(s, errors="coerce", utc=True)


def parse_kw(t):
    if t is None or (isinstance(t, float) and np.isnan(t)):
        return []
    t = re.sub(r"[\[\]\"']", " ", str(t))
    parts = re.split(r"[;,|\n]", t)
    return sorted({re.sub(r"\s+", " ", p).strip().lower() for p in parts if 1 < len(p.strip()) < 80})


def main():
    path = os.path.join(PROJ, CFG["raw_csv"])
    df = pd.read_csv(path, low_memory=False)
    log(f"loaded {len(df):,} rows x {df.shape[1]} columns")
    P = df[df.record_type == "paper"].copy()
    R = df[df.record_type == "Official_Review"].copy()
    C = df[df.record_type.isin(["Official_Comment", "Public_Comment"])].copy()
    del df

    # ---------- corpus of every submission (used for keyword statistics and the near-paper radar) ----------
    P["text"] = (P.paper_title.fillna("").astype(str) + ". " + P.paper_abstract.fillna("").astype(str)).map(clean_ws)
    corpus = P[["forum", "paper_number", "paper_title", "paper_abstract", "paper_primary_area", "paper_status", "text"]].copy()
    corpus = corpus.drop_duplicates("forum").reset_index(drop=True)
    corpus["cidx"] = np.arange(len(corpus))
    corpus.to_parquet(os.path.join(D_PROC, "corpus_all.parquet"), index=False)

    # ---------- eligible papers: active or withdrawn, at least one review, abstract, area, rating ----------
    el = P[P.paper_status.isin(CFG["statuses"]) & (P.agg_n_reviews.fillna(0) >= 1) & (P.paper_abstract_words.fillna(0) >= 1)
           & P.paper_primary_area.notna() & P.agg_rating_mean.notna()].drop_duplicates("forum").copy()
    el = el.sort_values("paper_number").reset_index(drop=True)
    el["idx"] = np.arange(len(el))
    log(f"eligible papers: {len(el):,} (active {(el.paper_status == CFG['statuses'][0]).sum():,}, withdrawn {(el.paper_status == 'Withdrawn').sum():,})")

    R = R[R.forum.isin(el.forum)].copy()
    for s in SCORES:
        R[s] = pd.to_numeric(R[s], errors="coerce")
    R["cdate_t"] = to_time(R["cdate"]) if "cdate" in R else pd.NaT
    R["mdate_t"] = to_time(R["mdate"]) if "mdate" in R else pd.NaT
    R["edited_after_h"] = (R.mdate_t - R.cdate_t).dt.total_seconds() / 3600
    for c in ["critical_strengths", "critical_weaknesses", "questions_for_authors", "paper_summary"]:
        if c not in R:
            R[c] = ""
        R[c] = R[c].fillna("").astype(str)
    R["weak_words"] = R.critical_weaknesses.str.split().str.len().fillna(0)
    R["review_words"] = (R.critical_weaknesses + " " + R.critical_strengths + " " + R.questions_for_authors + " " + R.paper_summary).str.split().str.len()
    R = R.merge(el[["forum", "idx"]], on="forum", how="left")
    R = R.reset_index(drop=True)
    R["ridx"] = np.arange(len(R))
    keep_r = ["ridx", "idx", "forum", "note_id", "signer"] + SCORES + ["critical_strengths", "critical_weaknesses", "questions_for_authors",
              "paper_summary", "weak_words", "review_words", "edited_after_h"] + \
             [c for c in ["flag_for_ethics_review", "details_of_ethics_concerns"] if c in R]
    R[keep_r].to_parquet(os.path.join(D_PROC, "reviews.parquet"), index=False)

    # ---------- paper-level aggregates computed from the individual reviews ----------
    g = R.groupby("idx")
    A = pd.DataFrame({"n_reviews": g.size()})
    for s in SCORES:
        A[f"{s}_mean"] = g[s].mean()
    A["rating_std"] = g["rating"].std().fillna(0.0)
    A["rating_range"] = g["rating"].max() - g["rating"].min()
    A["rating_min"] = g["rating"].min()
    A["rating_max"] = g["rating"].max()
    w = R.assign(rw=R.rating * R.confidence)
    A["rating_conf_weighted"] = w.groupby("idx").rw.sum() / R.groupby("idx").confidence.sum()
    A["review_words_mean"] = g["review_words"].mean()
    A["n_edited_reviews"] = R.assign(e=(R.edited_after_h > 24).astype(int)).groupby("idx").e.sum()
    A = A.reset_index()

    # ---------- discussion features from the comment threads ----------
    C = C[C.forum.isin(el.forum)].copy()
    C["comment"] = C.get("comment", pd.Series("", index=C.index)).fillna("").astype(str)
    C["role"] = C.role.fillna("Unknown").astype(str)
    low = C.comment.str.lower()
    raise_pat = r"(?:rais(?:e|ed|ing) (?:my|the) (?:score|rating)|increas(?:e|ed|ing) (?:my|the) (?:score|rating)|updated? (?:my|the) (?:score|rating) to|will raise|have raised|score (?:has been|was) (?:raised|increased))"
    keep_pat = r"(?:keep (?:my|the) (?:score|rating)|maintain (?:my|the) (?:score|rating)|retain (?:my|the) (?:score|rating)|my (?:score|rating) (?:remains|unchanged)|stand by my (?:score|rating))"
    lower_pat = r"(?:lower(?:ed)? (?:my|the) (?:score|rating)|decreas(?:e|ed|ing) (?:my|the) (?:score|rating)|reduc(?:e|ed|ing) (?:my|the) (?:score|rating))"
    rv = C.role.str.contains("Reviewer")
    C["sig_raise"] = (rv & low.str.contains(raise_pat, regex=True)).astype(int)
    C["sig_keep"] = (rv & low.str.contains(keep_pat, regex=True)).astype(int)
    C["sig_lower"] = (rv & low.str.contains(lower_pat, regex=True)).astype(int)
    C["is_author"] = (C.role == "Authors").astype(int)
    C["is_reviewer"] = rv.astype(int)
    C["is_ac"] = C.role.str.contains("Area_Chair").astype(int)
    C["words"] = C.comment.str.split().str.len()
    hap = pd.to_numeric(C.get("hours_after_parent", pd.Series(np.nan, index=C.index)), errors="coerce")
    C["author_latency_h"] = np.where(C.is_author == 1, hap, np.nan)
    gc = C.groupby("forum")
    D = pd.DataFrame({"n_comments": gc.size(), "n_author_comments": gc.is_author.sum(), "n_reviewer_comments": gc.is_reviewer.sum(),
                      "n_ac_comments": gc.is_ac.sum(), "author_words": C.assign(x=C.words * C.is_author).groupby("forum").x.sum(),
                      "author_latency_h_median": gc.author_latency_h.median(), "sig_raise": gc.sig_raise.sum(), "sig_keep": gc.sig_keep.sum(),
                      "sig_lower": gc.sig_lower.sum()}).reset_index()
    C[["forum", "role", "words", "sig_raise", "sig_keep", "sig_lower"] + [c for c in ["thread_depth", "hours_after_parent"] if c in C]].to_parquet(
        os.path.join(D_PROC, "comments_light.parquet"), index=False)

    el["text"] = (el.paper_title.fillna("").astype(str) + ". " + el.paper_abstract.fillna("").astype(str)).map(clean_ws)
    el["keywords_list"] = el.paper_keywords.map(parse_kw) if "paper_keywords" in el else [[]] * len(el)
    el["withdrawn"] = (el.paper_status == "Withdrawn").astype(int)
    keep_p = ["idx", "forum", "paper_number", "paper_title", "paper_abstract", "paper_primary_area", "paper_status", "withdrawn", "text",
              "keywords_list", "paper_abstract_words"]
    Pp = el[keep_p].merge(A, on="idx", how="left").merge(D, on="forum", how="left")
    for c in ["n_comments", "n_author_comments", "n_reviewer_comments", "n_ac_comments", "author_words", "sig_raise", "sig_keep", "sig_lower"]:
        Pp[c] = Pp[c].fillna(0)
    Pp["has_author_response"] = (Pp.n_author_comments > 0).astype(int)
    Pp["cidx"] = Pp.forum.map(dict(zip(corpus.forum, corpus.cidx))).astype(int)
    rng = np.random.default_rng(SEED)
    Pp["split"] = np.where(rng.random(len(Pp)) < CFG["test_frac"], "test", "train")
    Pp.to_parquet(os.path.join(D_PROC, "papers.parquet"), index=False)

    man = {"n_rows_raw": int(len(P) + len(R) + len(C)), "n_submissions_all": int(len(corpus)), "n_papers": int(len(Pp)),
           "n_active": int((Pp.paper_status == CFG["statuses"][0]).sum()), "n_withdrawn": int(Pp.withdrawn.sum()),
           "n_reviews": int(len(R)), "n_comments": int(len(C)), "n_author_comments": int(C.is_author.sum()),
           "n_reviewer_comments": int(C.is_reviewer.sum()), "n_areas": int(Pp.paper_primary_area.nunique()),
           "mean_reviews_per_paper": float(Pp.n_reviews.mean()), "mean_rating": float(Pp.rating_mean.mean()),
           "papers_with_author_response": int(Pp.has_author_response.sum()), "papers_with_raise_signal": int((Pp.sig_raise > 0).sum()),
           "n_train": int((Pp.split == "train").sum()), "n_test": int((Pp.split == "test").sum())}
    jdump(man, os.path.join(D_PROC, "manifest.json"))
    res_update("data", man)
    log("data manifest: " + ", ".join(f"{k}={v:,}" if isinstance(v, int) else f"{k}={v:.3f}" for k, v in man.items()))


if __name__ == "__main__":
    main()
