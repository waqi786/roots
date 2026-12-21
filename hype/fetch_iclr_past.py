"""
ROOTS Hype Trend - step 1. Collect ICLR 2023, 2024, 2025 and 2026 papers from OpenReview.

Run on a machine that can reach OpenReview (for example your laptop):
    python -m pip install openreview-py pandas
    python hype/fetch_iclr_past.py
then put iclr_2023_2026_papers.csv in data/raw/.

Login: set OPENREVIEW_USERNAME and OPENREVIEW_PASSWORD as environment variables, or just press
Enter when asked to fetch without login (slower, but the data is public).
Output: iclr_2023_2026_papers.csv (one row per paper) in the same folder.
Each year is saved in cache_years/ as soon as it is done, so you can stop and run again.
"""
import os, re, json, time, getpass
import pandas as pd

YEARS = [2023, 2024, 2025, 2026]
OUT = "iclr_2023_2026_papers.csv"
CACHE = "cache_years"
os.makedirs(CACHE, exist_ok=True)


def val(x):
    """OpenReview v2 wraps fields as {'value': ...}; v1 does not."""
    if isinstance(x, dict) and "value" in x:
        return x["value"]
    return x


def first_number(s):
    if s is None:
        return None
    if isinstance(s, (int, float)):
        return float(s)
    m = re.match(r"\s*(-?\d+(?:\.\d+)?)", str(s))
    return float(m.group(1)) if m else None


def decision_from_venue(venue, venueid):
    v = (venue or "").lower()
    vid = (venueid or "").lower()
    if "withdraw" in v or "withdrawn" in vid:
        return "withdrawn"
    if "desk" in v or "desk_rejected" in vid:
        return "desk_reject"
    if "submitted to" in v or "rejected" in vid:
        return "reject"
    if any(k in v for k in ("poster", "oral", "spotlight", "notable", "top 5", "top 25", "accept")):
        return "accept"
    if vid.endswith("/conference") or vid == f"iclr.cc/{YEARS[-1]}/conference":
        return "accept"
    return "unknown"


def login():
    user = os.environ.get("OPENREVIEW_USERNAME") or input("OpenReview email (Enter = no login): ").strip()
    pw = os.environ.get("OPENREVIEW_PASSWORD") or (getpass.getpass("OpenReview password: ") if user else "")
    import openreview
    kw = dict(username=user, password=pw) if user else {}
    c2 = openreview.api.OpenReviewClient(baseurl="https://api2.openreview.net", **kw)
    c1 = openreview.Client(baseurl="https://api.openreview.net", **kw)
    return c1, c2


def reviews_from_replies(replies, v2):
    ratings, conf = [], []
    for r in replies or []:
        invs = r.get("invitations") or [r.get("invitation", "")]
        if not any(i.endswith("Official_Review") for i in invs):
            continue
        c = r.get("content", {})
        rating = val(c.get("rating")) if "rating" in c else val(c.get("recommendation"))
        x = first_number(rating)
        if x is not None:
            ratings.append(x)
            cf = first_number(val(c.get("confidence")))
            conf.append(cf if cf is not None else "")
    return ratings, conf


def fetch_v2(c2, year):
    notes = c2.get_all_notes(invitation=f"ICLR.cc/{year}/Conference/-/Submission", details="replies")
    rows = []
    for n in notes:
        c = n.content
        ratings, conf = reviews_from_replies((n.details or {}).get("replies"), True)
        rows.append(dict(
            year=year, id=n.id, number=n.number,
            title=val(c.get("title")) or "", abstract=val(c.get("abstract")) or "",
            keywords="; ".join(val(c.get("keywords")) or []),
            primary_area=val(c.get("primary_area")) or "",
            venue=val(c.get("venue")) or "", venueid=val(c.get("venueid")) or "",
            ratings=";".join(str(x) for x in ratings), confidences=";".join(str(x) for x in conf)))
    return rows


def fetch_v1(c1, year):
    notes = c1.get_all_notes(invitation=f"ICLR.cc/{year}/Conference/-/Blind_Submission", details="directReplies")
    rows = []
    for n in notes:
        c = n.content
        ratings, conf = reviews_from_replies((n.details or {}).get("directReplies"), False)
        rows.append(dict(
            year=year, id=n.forum, number=n.number,
            title=c.get("title", ""), abstract=c.get("abstract", ""),
            keywords="; ".join(c.get("keywords") or []), primary_area=c.get("Please_choose_the_closest_area_that_your_submission_falls_into", ""),
            venue=c.get("venue", ""), venueid=c.get("venueid", ""),
            ratings=";".join(str(x) for x in ratings), confidences=";".join(str(x) for x in conf)))
    return rows


def main():
    c1, c2 = login()
    frames = []
    for y in YEARS:
        path = os.path.join(CACHE, f"iclr_{y}.csv")
        if os.path.exists(path):
            df = pd.read_csv(path, dtype=str, keep_default_na=False)
            print(f"{y}: loaded from cache ({len(df)} papers)")
        else:
            t0 = time.time()
            print(f"{y}: fetching from OpenReview (a few minutes) ...")
            rows = fetch_v1(c1, y) if y <= 2023 else fetch_v2(c2, y)
            df = pd.DataFrame(rows)
            df["decision"] = [decision_from_venue(v, i) for v, i in zip(df.venue, df.venueid)]
            df.to_csv(path, index=False)
            print(f"{y}: {len(df)} papers in {(time.time() - t0) / 60:.1f} min")
        frames.append(df)
    df = pd.concat(frames, ignore_index=True)
    r = df.ratings.astype(str).str.split(";").apply(lambda xs: [float(x) for x in xs if x not in ("", "nan")])
    df["n_reviews"] = r.apply(len)
    df["mean_rating"] = r.apply(lambda xs: round(sum(xs) / len(xs), 4) if xs else "")
    df.to_csv(OUT, index=False)
    print("\nsaved", OUT)
    print(pd.crosstab(df.year, df.decision, margins=True))
    print("papers with ratings per year:\n", df[df.n_reviews > 0].groupby("year").size())


if __name__ == "__main__":
    main()
