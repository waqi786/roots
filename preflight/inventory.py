import os, json, time
import pandas as pd, numpy as np
PROJ = os.environ["PROJ"]
t0 = time.time()
df = pd.read_csv(os.path.join(PROJ, "data/raw/ICLR2027_ALL_DATA.csv"), low_memory=False)
print(f"rows {len(df):,}  columns {df.shape[1]}  load {time.time()-t0:.0f}s")
print("\n== record_type ==\n" + df.record_type.value_counts().to_string())
P = df[df.record_type == "paper"]
R = df[df.record_type == "Official_Review"]
C = df[df.record_type.isin(["Official_Comment", "Public_Comment"])]
print("\n== paper_status ==\n" + P.paper_status.value_counts(dropna=False).to_string())
ok = P.paper_status.isin(["Active / under review", "Withdrawn"])
el = P[ok & (P.agg_n_reviews.fillna(0) >= 1) & (P.paper_abstract_words.fillna(0) >= 1) & P.paper_primary_area.notna() & P.agg_rating_mean.notna()]
print(f"\nELIGIBLE papers (active or withdrawn, >=1 review, abstract, area, rating): {len(el):,}")
print(f"  of which active {int((el.paper_status=='Active / under review').sum()):,}  withdrawn {int((el.paper_status=='Withdrawn').sum()):,}")
print(f"  papers with no review at all: {int((P.agg_n_reviews.fillna(0)<1).sum()):,}")
Re = R[R.forum.isin(el.forum)]
Ce = C[C.forum.isin(el.forum)]
print(f"  reviews of eligible papers {len(Re):,}   comments {len(Ce):,}")
print("  reviews per paper:\n" + el.agg_n_reviews.value_counts().sort_index().to_string())
print(f"  mean rating {el.agg_rating_mean.mean():.3f}  std {el.agg_rating_mean.std():.3f}")
print("  rating values in reviews:\n" + R.rating.value_counts().sort_index().to_string() if "rating" in R else "no rating col")
print(f"\n== primary areas ({el.paper_primary_area.nunique()}) ==\n" + el.paper_primary_area.value_counts().to_string())
print("\n== abstract words ==\n" + el.paper_abstract_words.describe().to_string())
def nn(X, name):
    X = X.dropna(axis=1, how="all")
    print(f"\n== non-null columns in {name} rows ({len(X):,}) ==")
    for c in X.columns:
        v = X[c]
        extra = ""
        if v.dtype == object:
            extra = f" mean_chars {v.dropna().astype(str).str.len().mean():.0f}"
        print(f"  {c}: {v.notna().sum():,}{extra}")
nn(P.head(200000), "paper"); nn(R, "Official_Review"); nn(C, "comment")
if "role" in C: print("\n== comment roles ==\n" + C.role.value_counts().to_string())
json.dump({"n_rows": int(len(df)), "n_paper_rows": int(len(P)), "n_eligible": int(len(el)), "n_reviews_eligible": int(len(Re)),
           "n_comments_eligible": int(len(Ce)), "n_areas": int(el.paper_primary_area.nunique())},
          open(os.path.join(PROJ, "preflight/inventory.json"), "w"), indent=1)
print(f"\ninventory done in {time.time()-t0:.0f}s")
