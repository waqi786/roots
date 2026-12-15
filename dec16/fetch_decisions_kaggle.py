# ROOTS - December 16: download the ICLR 2027 decisions (run as ONE Kaggle notebook cell, Internet ON).
# Output: /kaggle/working/iclr2027_decisions.csv  (one row per submission: forum, number, venueid, venue, decision, tier)
# Works without a login (public data). If OpenReview asks for one, add Kaggle secrets OR_USER and OR_PASS.
import subprocess, sys
subprocess.run([sys.executable, "-m", "pip", "install", "-q", "openreview-py"], check=True)
import openreview, pandas as pd, os

kw = {"baseurl": "https://api2.openreview.net"}
try:
    from kaggle_secrets import UserSecretsClient
    s = UserSecretsClient(); kw.update(username=s.get_secret("OR_USER"), password=s.get_secret("OR_PASS"))
except Exception:
    pass                                            # guest access is enough for public decisions
client = openreview.api.OpenReviewClient(**kw)

V = "ICLR.cc/2027/Conference"
groups = [(V, "accept"), (V + "/Rejected_Submission", "reject"), (V + "/Withdrawn_Submission", "withdrawn"),
          (V + "/Desk_Rejected_Submission", "desk_reject"), (V + "/Submission", "no_decision_yet")]
rows = []
for vid, lab in groups:
    notes = client.get_all_notes(content={"venueid": vid})
    print(f"{lab:16s} {vid:45s} {len(notes):6d}")
    for n in notes:
        venue = (n.content.get("venue") or {}).get("value", "")
        tier = next((t for t in ["Oral", "Spotlight", "Poster"] if t.lower() in venue.lower()), "") if lab == "accept" else ""
        rows.append({"forum": n.forum, "number": n.number, "venueid": vid, "venue": venue, "decision": lab, "tier": tier})
df = pd.DataFrame(rows).drop_duplicates("forum")
out = "/kaggle/working/iclr2027_decisions.csv"
df.to_csv(out, index=False)
print("\nsaved", out, len(df), "rows")
print(df.decision.value_counts().to_string())
print(df[df.decision == "accept"].tier.value_counts().to_string())
if (df.decision == "accept").sum() == 0:
    print("\n!! No accepted papers yet: the decisions are probably not public. Run this cell again later.")
