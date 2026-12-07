"""Write LaTeX tables from results/results.json (every value is read from the file)."""
import json, os
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
R = json.load(open(os.path.join(ROOT, "results", "results.json")))
OUT = os.path.join(ROOT, "paper", "tables", "tables_auto.tex")
f2 = lambda x: f"{x:.2f}"; f3 = lambda x: f"{x:.3f}"; pc = lambda x: f"{100*x:.1f}\\%"
def fmt_p(p):
    return "$<10^{-3}$" if p < 1e-3 else f"{p:.3f}"
L = []
w = L.append
# T1 judges
w("% ---- Table: judge ladder")
w("\\begin{table}[t]\\centering\\small")
w("\\begin{tabular}{lccccc}\\toprule")
w("Judge & Mean entail. & AUC vs.\\ cousin & AUC vs.\\ random & $\\rho$ with 72B & Unparsed \\\\ \\midrule")
names = {"q72": "72B (AWQ)", "q32": "32B", "q14": "14B", "q7": "7B", "phi4": "Phi-4 (14B class)"}
for k in ["q72", "q32", "q14", "q7", "phi4"]:
    j = [x for x in R["judge_ladder"]["judges"] if x["judge"] == k][0]
    w(f"{names[k]} & {f2(j['mean_entail'])} & {f2(j['auc_member_vs_cousin'])} & {f2(j['auc_member_vs_random'])} & {f2(j['spearman_with_q72'])} & {pc(j['unparsed_share'])} \\\\")
w("\\bottomrule\\end{tabular}")
w(f"\\caption{{Judge ladder on {R['judge_ladder']['items']:,} sampled items. $\\rho$ is the Spearman correlation of node-level scores with the 72B judge.}}\\label{{tab:judges}}")
w("\\end{table}\n")
# T2 per level
w("% ---- Table: per-level evaluation")
w("\\begin{table}[t]\\centering\\small")
w("\\begin{tabular}{rrcccccc}\\toprule")
w("Level & Nodes & Entail.\\ min & Faithful. & AUC nearest & AUC cousin & AUC random & Informat. \\\\ \\midrule")
for r in R["evaluation"]["per_level"]:
    if r["level"] > 11 or r["nodes_evaluated"] < 20: continue
    w(f"{r['level']} & {r['nodes_evaluated']:,} & {f2(r['entail_min'])} & {f2(r['faithfulness'])} & {f2(r['membership_auc'])} & {f2(r['membership_auc_cousin'])} & {f2(r['membership_auc_random'])} & {f2(r['informativeness'])} \\\\")
w("\\bottomrule\\end{tabular}")
w("\\caption{Node-level evaluation by tree level (levels with at least 20 evaluated nodes). AUC nearest is membership against the nearest outsider, AUC cousin against papers from sibling branches, AUC random against random papers.}\\label{tab:levels}")
w("\\end{table}\n")
# T3 taxonomy
w("% ---- Table: taxonomy prevalence and agreement")
w("\\begin{table}[t]\\centering\\small")
w("\\begin{tabular}{lrlr}\\toprule")
w("Weakness & Reviews & Strength & Reviews \\\\ \\midrule")
prev = R["critique"]["review_level_prevalence"]
wk = [("novelty","Novelty"),("generalization","Generalisation"),("ablation","Ablation"),("significance","Significance"),("theory","Theory"),("baselines","Baselines"),("benchmarks","Benchmarks"),("clarity","Clarity"),("efficiency","Efficiency"),("reproducibility","Reproducibility"),("related_work","Related work")]
st = [("s_novelty","Novelty"),("s_empirical","Empirical"),("s_significance","Significance"),("s_theory","Theory"),("s_clarity","Clarity"),("s_resource","Resource"),("s_simplicity","Simplicity"),("s_insight","Insight")]
for i in range(max(len(wk), len(st))):
    a = f"{wk[i][1]} & {pc(prev[wk[i][0]])}" if i < len(wk) else " & "
    b = f"{st[i][1]} & {pc(prev[st[i][0]])}" if i < len(st) else " & "
    w(f"{a} & {b} \\\\")
w("\\bottomrule\\end{tabular}")
t = R["taxonomy"]
w(f"\\caption{{Share of the {t['reviews_tagged']:,} reviews that raise each category. Agreement on {t['validation_n']:,} validation reviews: mean kappa {f2(t['mean_kappa_q14_q32'])} (14B vs.\\ 32B), {f2(t['mean_kappa_q32_phi4'])} (32B vs.\\ Phi-4), {f2(t['mean_kappa_q14_phi4'])} (14B vs.\\ Phi-4).}}\\label{{tab:taxonomy}}")
w("\\end{table}\n")
# T4 coefficients
w("% ---- Table: rating model coefficients")
w("\\begin{table}[t]\\centering\\small")
w("\\begin{tabular}{lrrl}\\toprule")
w("Tag & Coef. & 95\\% CI & p \\\\ \\midrule")
c = R["critique"]["coefficients"]
rows = [("clarity","Weak: clarity"),("novelty","Weak: novelty"),("significance","Weak: significance"),("reproducibility","Weak: reproducibility"),("baselines","Weak: baselines"),("theory","Weak: theory"),("benchmarks","Weak: benchmarks"),("generalization","Weak: generalisation"),("related_work","Weak: related work"),("ablation","Weak: ablation"),("efficiency","Weak: efficiency"),("s_novelty","Strength: novelty"),("s_simplicity","Strength: simplicity"),("s_insight","Strength: insight"),("s_clarity","Strength: clarity"),("s_resource","Strength: resource"),("s_theory","Strength: theory"),("s_empirical","Strength: empirical"),("s_significance","Strength: significance")]
for k, n in rows:
    v = c[k]
    w(f"{n} & {v['coef']:+.3f} & [{v['ci'][0]:+.3f}, {v['ci'][1]:+.3f}] & {fmt_p(v['p'])} \\\\")
w("\\bottomrule\\end{tabular}")
w(f"\\caption{{Linear model of reviewer rating on review tags ($n={R['critique']['rating_model_n']:,}$, $R^2={R['critique']['rating_model_r2']:.2f}$). Coefficients are in rating points.}}\\label{{tab:coef}}")
w("\\end{table}\n")
# T5 structure and utility
w("% ---- Table: structure and utility")
w("\\begin{table}[t]\\centering\\small")
w("\\begin{tabular}{lrrrr}\\toprule")
w("Method & $K$ & NMI with area & Rating Spearman & Rating MAE \\\\ \\midrule")
nmi = R["structure"]["NMI_area"]
util = {(r["method"], r["K"]): r for r in R["utility"]["rows"]}
for meth, label in [("tree", "Blossom tree"), ("kmeans", "$k$-means"), ("balanced_kmeans", "Balanced $k$-means")]:
    for K in [2548, 319]:
        if str(K) not in nmi[meth]: continue
        u = util.get((meth, K))
        sp = f"{u['rating_spearman']:.3f}" if u and u["rating_spearman"] == u["rating_spearman"] else "n/a"
        ma = f"{u['rating_MAE']:.3f}" if u else "n/a"
        w(f"{label} & {K} & {nmi[meth][str(K)]:.3f} & {sp} & {ma} \\\\")
w("\\bottomrule\\end{tabular}")
w("\\caption{Agreement with the 21 primary areas, and held-out rating prediction from cluster means. Lower MAE and higher Spearman are better.}\\label{tab:structure}")
w("\\end{table}\n")
blocks, cur, name = {}, [], None
names = {"judge": "tab_judges", "per-level": "tab_levels", "taxonomy": "tab_taxonomy", "rating": "tab_coef", "structure": "tab_structure"}
for line in L:
    if line.startswith("% ---- Table:"):
        if name: blocks[name] = cur
        cur = []; key = line.split(":", 1)[1].strip().split(":")[0].split()[0]
        name = {"judge": "tab_judges", "per-level": "tab_levels", "taxonomy": "tab_taxonomy", "rating": "tab_coef", "structure": "tab_structure"}[key]
    cur.append(line)
blocks[name] = cur
for n, body in blocks.items():
    open(os.path.join(ROOT, "paper", "tables", n + ".tex"), "w").write("\n".join(body) + "\n")
print("tables written:", sorted(blocks))

# ---- extra tables: forecast models, measure groups, tree sizes (appendix and forecast section)
def write(name, lines):
    open(os.path.join(ROOT, "paper", "tables", name + ".tex"), "w").write("\n".join(lines) + "\n")
write("tab_models", [
"\\begin{table}[t]\\centering\\small",
"\\begin{tabular}{llp{4.6cm}}\\toprule",
"Model & Column & How the score is built \\\\ \\midrule",
"M1 & raw\\_mean & Mean of the reviewer ratings for the paper. \\\\",
"M2 & confidence\\_weighted & Mean of the ratings, weighted by reviewer confidence. \\\\",
"M3 & tree\\_calibrated & The paper's mean rating shrunk towards the mean of its tree node. \\\\",
"M4 & multi\\_dimension & Standardised mean rating (weight 1.0), soundness (0.5), presentation (0.25), informativeness (0.25), minus the rating spread (0.25). \\\\",
"M5 & multi\\_dimension\\_tree\\_calibrated & M4 shrunk towards its tree node mean. \\\\",
"\\bottomrule\\end{tabular}",
f"\\caption{{The five forecast models. Each model gives every active paper a probability of acceptance at the assumed rate of {int(100*R['forecast']['assumed_accept_rate'])}\\%.}}\\label{{tab:models}}",
"\\end{table}"])
groups = [
 ("Ratings and review scores", 10, "mean rating, calibrated rating, rating spread, soundness, presentation, confidence, number of reviews"),
 ("Criticisms", 11, "11 weakness categories, for example novelty, baselines, benchmarks, clarity"),
 ("Praise", 8, "8 strength categories, for example novelty, empirical, theory, insight"),
 ("Discussion", 7, "authors responded, reviewer replied, score raised, score kept, response time"),
 ("Description quality", 11, "entailment, faithfulness, outsider fit, specificity gap"),
 ("Tree context", 4, "topic size, crowdedness, abstract length, withdrawn share"),
]
rows = ["\\begin{table}[t]\\centering\\small", "\\begin{tabular}{lrl}\\toprule", "Group & Measures & Examples \\\\ \\midrule"]
for g, n, ex in groups:
    rows.append(f"{g} & {n} & {ex} \\\\")
rows += [f"Total & {sum(n for _, n, _ in groups)} & \\\\", "\\bottomrule\\end{tabular}",
         "\\caption{The 51 measures that colour the tree in the viewer, grouped.}\\label{tab:groups}", "\\end{table}"]
write("tab_groups", rows)
K = R["tree"]["K_by_level"]
rows = ["\\begin{table}[t]\\centering\\small", "\\begin{tabular}{rrrrr}\\toprule", "Level & Topics & Level & Topics & \\\\ \\midrule"]
items = sorted(K.items(), key=lambda kv: int(kv[0]))
half = (len(items) + 1) // 2
for a, b in zip(items[:half], items[half:] + [None] * (half - len(items[half:]))):
    left = f"{a[0]} & {a[1]:,}"
    right = f"{b[0]} & {b[1]:,}" if b else " & "
    rows.append(f"{left} & {right} \\\\")
rows += ["\\bottomrule\\end{tabular}",
         f"\\caption{{Number of topics at each tree level ({R['tree']['n_levels']} levels; level 1 is the lowest internal level, and the top level is the single root).}}\\label{{tab:sizes}}", "\\end{table}"]
write("tab_sizes", rows)
print("extra tables written")
