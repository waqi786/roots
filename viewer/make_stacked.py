"""Builds results/viewer/stacked.html: the ROOTS Topic Flow page for ICLR 2023-2027.

Same page as the ROOTS-Shift Topic Flow (src/stacked_template.html, copied from waqi786/ROOTS-Shift),
filled with the ICLR data: every accepted or rejected ICLR paper of 2023-2027 placed on the ICLR 2027
level-aware ROOTS tree with the ROOTS-Shift rule (hype/hype.py). ICLR has no new ROOTS-Grow nodes,
so the older-topic parts of the page stay empty. Run after hype/hype.py:  python3 viewer/make_stacked.py
"""
import os, re, json, gzip, base64
import numpy as np, pandas as pd
fmt2 = lambda x: f"{x:+.2f}".replace('+', '') if x < 0 else f"{x:.2f}"

REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
YEARS = [2023, 2024, 2025, 2026, 2027]
A = json.load(gzip.open(f"{REPO}/viewer/data/atlas_level_aware.json.gz"))
H = json.load(open(f"{REPO}/results/hype/hype_view.json"))
lev, par, lab, txt = A["lev"], A["par"], A["label"], A["text"]
N, NP = len(lev), A["meta"]["n_papers"]
Nd, off = H["nodes"], H["nodes"]["offset"]
TRC = ["", "rising", "new", "stable", "declining"]

# ---- papers: accepted or rejected only, every year (same population as the Hype Trend tab)
P = pd.read_csv(f"{REPO}/results/hype/placements_2023_2027.csv.gz")
P = P[P.decision.isin(["accept", "reject"])].reset_index(drop=True)
titles = {}
raw = f"{REPO}/data/raw/iclr_2023_2026_papers.csv"
if os.path.exists(raw):
    R = pd.read_csv(raw, usecols=["id", "title"])
    titles = dict(zip(R.id.astype(str), R.title.astype(str)))
for i in range(NP):
    titles[str(A["cmp"]["ids"][i])] = lab[i]
P["title"] = [titles.get(str(x), "") for x in P.id]

# ---- mean 2027 rating under every topic (accepted + rejected 2027 papers), for the hype map
rs, rn = np.zeros(N), np.zeros(N)
for l1, r in zip(P[(P.year == 2027) & P.rating.notna()].level1_node.values, P[(P.year == 2027) & P.rating.notna()].rating.values):
    v = int(l1)
    while v >= 0:
        rs[v] += r; rn[v] += 1; v = par[v]

def short(i):
    return str(lab[i]).split(":")[0].strip() or f"Topic {i}"

a27 = np.zeros(N, int)
for i in range(NP):
    v = par[i]
    while v >= 0:
        a27[v] += 1; v = par[v]
nodes = []
for i in range(NP, N):
    k = i - off
    sl = Nd["sl"][k]
    nodes.append(dict(i=i, id=int(A["id"][i]) if str(A["id"][i]).lstrip("-").isdigit() else i, l=int(lev[i]), p=int(par[i]),
                      n=short(i), s=str(txt[i]).split("\n\nSubtopics:")[0][:600], c=[int(a[k]) for a in Nd["n"]],
                      t=TRC[Nd["tr"][k]] if Nd["tr"][k] else "", sl=None if sl is None else round(float(sl), 3),
                      r=round(float(rs[i] / rn[i]), 3) if rn[i] else None, a27=int(a27[i])))
root = int([i for i in range(NP, N) if par[i] < 0][0])
PP = dict(y=[YEARS.index(int(y)) for y in P.year], i=P.id.astype(str).tolist(), t=P.title.str.strip().tolist(),
          r=[None if pd.isna(x) else round(float(x), 2) for x in P.rating], l=P.level1_node.astype(int).tolist(),
          a=[""] * len(P), b=[""] * len(P), o=[-1] * len(P))
# ---- hype map points: exactly the topics, ratings and filter of the Hype Trend tab (hype/hype.py),
# so the rho on this page is the same number: topic = lowest ancestor at or above the level, rating = mean z
# rating of the 2027 accepted/rejected papers by their true tree position, topics with fewer than 4 submissions left out
dec = pd.read_csv(f"{REPO}/results/decisions/iclr2027_decisions.csv").set_index("forum").decision.astype(str).str.lower()
r27 = np.array([A["sc"]["avg_rating"][i] if A["sc"]["avg_rating"][i] is not None else np.nan for i in range(NP)], float)
keep = np.array([dec.get(str(A["cmp"]["ids"][i]), "") in ("accept", "reject") for i in range(NP)])
mu, sd = np.nanmean(r27[keep]), np.nanstd(r27[keep])
z = np.where(keep, (r27 - mu) / sd, np.nan)
HYP = {}
for L in (8, 6):
    Lv = H["levels"][str(L)]
    HYP[L] = [dict(i=int(n), sl=round(float(sl), 4), r=round(float(mu + rz * sd), 4)) for n, sl, rz, sz in zip(Lv["node"], Lv["slope"], Lv["rz"], Lv["size"]) if rz is not None and sz >= 4]
zs, zn, sz = np.zeros(N), np.zeros(N), np.zeros(N)
for i in range(NP):
    v = par[i]
    while v >= 0:
        sz[v] += 1
        if np.isfinite(z[i]): zs[v] += z[i]; zn[v] += 1
        v = par[v]
HYP[11] = [dict(i=i, sl=round(float(Nd["sl"][i - off]), 4), r=round(float(mu + zs[i] / zn[i] * sd), 4)) for i in range(NP, N) if lev[i] == 11 and zn[i] and sz[i] >= 4]
print("hype map points", {k: len(v) for k, v in HYP.items()})
D = dict(years=YEARS, tot=[int(x) for x in Nd["totals"]], root=root, nodes=nodes, grow={}, papers=PP, br={}, lost=[0] * 5, hy=HYP)
assert D["tot"] == [int((P.year == y).sum()) for y in YEARS], "paper totals differ from the Hype Trend tab"

# ---- the page: ROOTS-Shift template, made ICLR
t = open(f"{REPO}/src/stacked_template.html").read()
def rep(old, new, count=1):
    global t
    assert old in t, "template changed, not found: " + old[:70]
    t = t.replace(old, new) if count == 0 else t.replace(old, new, count)

# levels of the ICLR tree (root 16): 5 groups at 13, 20 areas at 11, 160 sub-fields at 8, 637 topics at 6
rep("const NAVLV=[10,8,5,3,1];", "const NAVLV=[13,11,8,6,4,1];")
rep("hyLv=5,", "hyLv=8,")
rep("const TIER={12:'All of NeurIPS',11:'Half of NeurIPS',10:'Group',9:'Large area',8:'Research area',7:'Theme',6:'Theme',5:'Sub-field',4:'Topic',3:'Topic',2:'Narrow topic',1:'First-layer topic'};",
    "const TIER={16:'All of ICLR',15:'All of ICLR',14:'Half of ICLR',13:'Group',12:'Large area',11:'Research area',10:'Area',9:'Theme',8:'Sub-field',7:'Sub-field',6:'Topic',5:'Topic',4:'Narrow topic',3:'Narrow topic',2:'Small topic',1:'First-layer topic'};")
rep("const TIERS=[{l:12,n:'All of NeurIPS'},{l:10,n:'Groups',c:5},{l:8,n:'Research areas',c:20},{l:5,n:'Sub-fields',c:165},{l:3,n:'Topics',c:660},{l:1,n:'First-layer topics',c:2643}];",
    "const TIERS=[{l:16,n:'All of ICLR'},{l:13,n:'Groups',c:5},{l:11,n:'Research areas',c:20},{l:8,n:'Sub-fields',c:159},{l:6,n:'Topics',c:637},{l:1,n:'First-layer topics',c:20384}];")
rep("L=v.type==='node'?NODE[v.i].l:12;show=v.type==='node'?targetLv(L):10;", "L=v.type==='node'?NODE[v.i].l:16;show=v.type==='node'?targetLv(L):13;")
rep("lv.add(x.type==='root'?12:NODE[x.i].l)", "lv.add(x.type==='root'?16:NODE[x.i].l)")
rep("(x.type==='root'?12:NODE[x.i].l)===l),cnt=l===12?1:", "(x.type==='root'?16:NODE[x.i].l)===l),cnt=l===16?1:")
rep("tier:l===12?'All of NeurIPS'", "tier:l===16?'All of ICLR'")
rep("(level ${L} of 12)", "(level ${L} of 16)")
rep("'Whole conference · level 12'", "'Whole conference · level 16'")
rep("T=v.type==='root'?10:targetLv(NODE[v.i].l);", "T=v.type==='root'?13:targetLv(NODE[v.i].l);")
rep("v.type==='root'?'level 10':'2021-2024 only'", "v.type==='root'?'level 13':'2021-2024 only'")
rep("desc(D.root,10).map(navRow)", "desc(D.root,13).map(navRow)")
# the ICLR tree has 4 nodes that skip a level, so open every node above the target level, not only the first one
rep("const desc=(i,lvl)=>{let cur=[i];while(cur.length&&NODE[cur[0]].l>lvl){const nx=[];cur.forEach(c=>(KIDS[c]||[]).forEach(k=>nx.push(k)));if(!nx.length)break;cur=nx}return cur};",
    "const desc=(i,lvl)=>{let cur=[i];for(let g=0;g<40&&cur.some(c=>NODE[c].l>lvl&&KIDS[c]);g++){const nx=[];cur.forEach(c=>{if(NODE[c].l>lvl&&KIDS[c])KIDS[c].forEach(k=>nx.push(k));else nx.push(c)});cur=nx}return cur};")
rep("""<button data-v="8">Areas (20)</button><button data-v="5" class="on">Sub-fields (165)</button><button data-v="3">Topics (660)</button>""",
    """<button data-v="11">Areas (20)</button><button data-v="8" class="on">Sub-fields (159)</button><button data-v="6">Topics (637)</button>""")
rep("({8:'research areas',5:'sub-fields',3:'topics'})[hyLv]", "({11:'research areas',8:'sub-fields',6:'topics'})[hyLv]")
rep("${l&&l<12?esc(ex(l)):''}", "${l&&l<16?esc(ex(l)):''}")
rep("${l===0?'5,286':nodesAt(l)", "${l===0?'40,768':nodesAt(l)")
rep("[[12,'All of NeurIPS','the whole conference'],[10,'Group','5 very broad groups'],[9,'Large area','10 pairs of research areas'],[8,'Research area','20 areas, a good first stop'],[6,'Theme','82 themes (levels 6-7)'],[5,'Sub-field','165 sub-fields, the size a research group works in'],[3,'Topic','660 topics (levels 3-4)'],[2,'Narrow topic','1,321 narrow topics'],[1,'First-layer topic','2,643 topics of about two 2025 papers each'],[0,'Paper','5,286 NeurIPS 2025 papers (the leaves)']]",
    "[[16,'All of ICLR','the whole conference'],[13,'Group','5 very broad groups'],[12,'Large area','10 pairs of research areas'],[11,'Research area','20 areas, a good first stop'],[10,'Area','40 areas'],[9,'Theme','80 themes'],[8,'Sub-field','159 sub-fields, the size a research group works in'],[6,'Topic','637 topics (levels 6-7)'],[4,'Narrow topic','2,548 narrow topics (levels 4-5)'],[1,'First-layer topic','20,384 topics of about two 2027 submissions each'],[0,'Paper','40,768 ICLR 2027 submissions (the leaves)']]")
rep("'165 sub-fields · growth 2021-2025 vs mean 2025 rating'", "'159 sub-fields · growth 2021-2025 vs mean 2025 rating'")

rep("function drawHype(){\n  const pts=nodesAt(hyLv).filter(n=>n.sl!=null&&n.r!=null)",
    "const HYP=L=>(D.hy[L]||[]).filter(h=>NODE[h.i]).map(h=>Object.assign({},NODE[h.i],{sl:h.sl,r:h.r}));\nfunction drawHype(){\n  const pts=HYP(hyLv)")
rep("const hy=nodesAt(5).filter(x=>x.sl!=null&&x.r!=null);", "const hy=HYP(8);")
# ---- Sir's notes (26 Dec): review score by default with green = good, names joined to their areas by a line,
# 2027 counts that match the tree, tree links in a new tab
rep("let colorBy='topic',", "let colorBy='score',")
rep('<div class="seg" id="sCol"><button data-v="topic" class="on">Topic</button><button data-v="score">Review score</button></div>',
    '<div class="seg" id="sCol"><button data-v="score" class="on">Review score</button><button data-v="topic">Topic</button></div>')
rep("colorBy='topic';$$('#sCol button').forEach(x=>x.classList.toggle('on',x.dataset.v==='topic'));", "colorBy='score';$$('#sCol button').forEach(x=>x.classList.toggle('on',x.dataset.v==='score'));")
rep("S=[[33,102,172],[103,169,207],[244,239,230],[239,138,98],[178,24,43]];", "S=[[215,48,39],[244,140,80],[247,226,128],[140,203,100],[26,152,80]];")
rep("background:linear-gradient(90deg,#2166ac,#67a9cf,#f4efe6,#ef8a62,#b2182b)", "background:linear-gradient(90deg,#d73027,#f48c50,#f7e280,#8ccb64,#1a9850)")
rep(" We refer to this pattern as the <b>hype penalty</b>.", "")
t = t.replace(">Hype map", ">Growth vs rating").replace("The Hype map relates", "The Growth vs rating map relates").replace('"Hype map" shows', '"Growth vs rating" shows').replace("Hype map: does", "Growth vs rating: does")
rep("$$('#sCol button').forEach(b=>b.onclick=", "syncScore();$$('#sCol button').forEach(b=>b.onclick=")
# sub-topic names inside a hovered area: a dot on the sub-area, a line to its name, names kept apart
rep("""    let bj=0,bt=0;yb.forEach((v,j)=>{const t=v-yt[j];if(j>yb.length*.12&&j<yb.length*.88&&t>bt){bt=t;bj=j}});
    if(bt>=13){const fs=Math.min(12.5,bt*.62),tw=x.name.length*fs*.58,xx=Math.max(box.l+tw/2+6,Math.min(box.l+box.w-tw/2-6,g.xs[bj]));labs+=`<text x="${xx}" y="${(yb[bj]+yt[bj])/2+fs*.35}" text-anchor="middle" font-size="${fs.toFixed(1)}" font-weight="700" fill="#fff" stroke="#0b0f15" stroke-width="3" paint-order="stroke" pointer-events="none">${esc(x.name)}</text>`}});""",
"""    let bj=0,bt=0;yb.forEach((v,j)=>{const t=v-yt[j];if(j>yb.length*.15&&j<yb.length*.6&&t>bt){bt=t;bj=j}});
    if(bt>=3)ANC.push({c,name:x.name,col:x.hatch||x.color,ax:g.xs[bj],ay:(yb[bj]+yt[bj])/2,bt})});
  {const fs=12.5,lh=fs+5,top=box.t+fs,bot=box.t+box.h-4;let A=ANC.sort((a,b)=>b.bt-a.bt).slice(0,9).sort((a,b)=>a.ay-b.ay);
   const lx=Math.min(box.l+box.w*.62,Math.max(...A.map(a=>a.ax),box.l)+40);A.forEach(a=>a.ly=a.ay);
   for(let q=0;q<A.length;q++){const lo=q?A[q-1].ly+lh:top;if(A[q].ly<lo)A[q].ly=lo}
   for(let q=A.length-1;q>=0;q--){const hi=q<A.length-1?A[q+1].ly-lh:bot;if(A[q].ly>hi)A[q].ly=hi}
   A.forEach(a=>{labs+=`<path d="M${a.ax},${a.ay}C${a.ax+24},${a.ay} ${lx-24},${a.ly} ${lx-6},${a.ly}" fill="none" stroke="#fff" stroke-width="3.2" opacity=".9"/><path d="M${a.ax},${a.ay}C${a.ax+24},${a.ay} ${lx-24},${a.ly} ${lx-6},${a.ly}" fill="none" stroke="${a.col}" stroke-width="1.8"/>`+
     `<circle cx="${a.ax}" cy="${a.ay}" r="4.2" fill="${a.col}" stroke="#fff" stroke-width="1.8"/><rect x="${lx-5}" y="${a.ly-5}" width="10" height="10" rx="2.5" fill="${a.col}" stroke="#000"/>`+
     `<text x="${lx+9}" y="${a.ly+4.3}" font-size="${fs}" font-weight="700" fill="#fff" stroke="#0b0f15" stroke-width="3.2" paint-order="stroke">${esc(a.name)}</text>`})}""")
rep("let acc=us.map(()=>0),paths='',labs='';", "let acc=us.map(()=>0),paths='',labs='';const ANC=[];")
# 2027 papers in the tree that are not counted (withdrawn or desk rejected), in the tooltip
rep("""<div class="h">${b.drill?(matchMedia('(hover:none)').matches?'Tap again to open it':'Click to open the topics inside'):'Deepest layer'}</div>`""",
    """${(()=>{const t=b.i!=null&&NODE[b.i]?NODE[b.i].a27:null,c=b.c[n-1];return t!=null&&t>c?`<div style="margin-top:6px;color:#c3ccd6;font-size:12px;max-width:300px;white-space:normal">The tree has ${t} ICLR ${Y[n-1]} paper${t>1?'s':''} here; ${t-c} withdrawn or desk-rejected ${t-c>1?'are':'is'} not counted, like in every year.</div>`:''})()}<div class="h">${b.drill?(matchMedia('(hover:none)').matches?'Tap again to open it':'Click to open the topics inside'):'Deepest layer'}</div>`""")
# links to the tree open in a new tab
rep('<a class="btn ml tl" href="index.html" id="treeLink">', '<a class="btn ml tl" href="index.html" id="treeLink" target="_blank" rel="noopener">')
rep('<a class="btn" href="index.html">', '<a class="btn" href="index.html" target="_blank" rel="noopener">')
rep('<a class="btn" href="index.html#node=${b.id}">', '<a class="btn" href="index.html#node=${b.id}" target="_blank" rel="noopener">')
t = t.replace("ROOTS-SHIFT · TOPIC FLOW", "ROOTS · ICLR TOPIC FLOW")
PEN = H['penalty']['8']
# text that belongs to the NeurIPS data or to ROOTS-Grow
rep("""Every accepted NeurIPS paper from 2021 to 2025 was placed on the NeurIPS 2025 ROOTS tree.""",
    """Every accepted or rejected ICLR paper from 2021 to 2025 was placed on the ICLR 2025 ROOTS tree.""")
rep("""<p class="lead">Data: all accepted NeurIPS papers 2021-2025 from OpenReview (17,842) with their reviews. The tree is the NeurIPS 2025 ROOTS entailment tree (5,286 papers, leaf-aware alpha = 0.5, Blossom matching). An older paper is placed by its best leaf-aware score against the 2,643 first-layer topics (all-mpnet-base-v2 on title and abstract) and inherits every parent topic. A 2025 paper is placed the same way with itself left out.</p>""",
    """<p class="lead">Data: all accepted and rejected ICLR papers 2021-2025 from OpenReview (64,739; withdrawn and desk-rejected papers are left out) with their ratings. The tree is the ICLR 2025 level-aware ROOTS tree (40,768 submissions). Every paper is placed with the ROOTS-Shift rule: 0.5 x similarity to a first-layer topic sentence + 0.5 x similarity to the mean of that topic's 2025 papers (all-mpnet-base-v2 on title and abstract), over all 20,384 first-layer topics, and it inherits every parent topic. A 2025 paper is placed the same way with itself left out. No new nodes are added.</p>""")
rep("""<b>Limits.</b> The map is the 2025 tree, so a topic that existed only before 2025 has no node of its own; ROOTS-Grow builds new branches for those papers. First-layer topics hold about two 2025 papers each, so their numbers are noisy; higher levels are steadier. Ratings are compared within 2025 only, because review scales changed over the years.""",
    """<b>Limits.</b> The map is the 2025 tree, so a topic that existed only before 2025 has no node of its own and its papers go to the closest 2025 topic. First-layer topics hold about two 2025 submissions each, so their numbers are noisy; higher levels are steadier. Ratings in the hype map are 2025 ratings only.""")
t = re.sub(r'<div class="foot"><b>Method\.</b>.*?</div>',
    '<div class="foot"><b>Method.</b> Each accepted or rejected paper is assigned to the first-layer topic with the highest ROOTS-Shift score (0.5 x topic sentence + 0.5 x mean of the topic\'s 2025 papers) and inherits all of that topic\'s ancestors in the ICLR 2025 level-aware ROOTS tree. No new nodes are added. Trend labels come from a bootstrap test on the 2021-2025 slope of each topic\'s share. Code and data: <a href="https://github.com/waqi786/roots" target="_blank" rel="noopener">github.com/waqi786/roots</a></div>', t, count=1, flags=re.S)
rep("""   ['69.6%','of 2025 papers return to their own first-layer pair when placed with themselves left out (chance 0.04%)'],
   ['84.3% · 88.9%','return to their own Sub-field and Research area'],
   ['0.74-0.98','agreement (Spearman) of topic trends when a second encoder, SPECTER, is used instead of MPNet'],
   ['0.35 vs 0.08','LLM entailment judge score of the chosen topic vs a random topic for the same paper'],
   ['17,842','accepted papers 2021-2025, plus 919 public rejected papers and 75,246 reviews'],
   ['5% rule','a paper with no topic above the 5th percentile of 2025 scores (0.628) counts as having no 2025 home']""",
    """   ['68.1%','of 2025 submissions return to their own Sub-field when placed with themselves left out (chance 0.6%)'],
   ['58.4% · 47.9%','return to their own Topic (level 6) and Narrow topic (level 4), against 0.16% and 0.04% by chance'],
   ['64,739','accepted or rejected papers: 3,792 (2021), 5,690 (2022), 8,610 (2023), 13,696 (2024), 32,951 (2025)'],
   ['__GR__','Spearman rho between a sub-field\\'s growth from 2024 to 2025 and its mean 2025 rating (95% CI __GLO__ to __GHI__), shown in the Hype Trend tab'],
   ['20,384','first-layer topics searched for every paper; each paper inherits all parents, so no new nodes are needed'],
   ['No new nodes','the ICLR 2025 tree stays as it is; older papers are only placed on it']""")
rep("<p class=\"pnote\">Accepted NeurIPS papers placed here, with links to OpenReview.", "<p class=\"pnote\">Accepted and rejected ICLR papers placed here, with links to OpenReview.")
rep("""Every topic of the NeurIPS 2025 ROOTS tree, from the five big groups down to the first layer.""",
    """Every topic of the ICLR 2025 ROOTS tree, from the five big groups down to the first layer.""")
rep("ROOTS-Shift · NeurIPS papers placed on the NeurIPS 2025 ROOTS topic tree · github.com/waqi786/ROOTS-Shift",
    "ROOTS · ICLR papers placed on the ICLR 2025 ROOTS topic tree · github.com/waqi786/roots")
rep("ROOTS-Shift · Topic Flow 2021-2025", "ROOTS · ICLR Topic Flow 2021-2025")
rep("<b>ROOTS-Shift · Topic Flow</b><small>NeurIPS 2021-2025 on the 2025 ROOTS tree</small>", "<b>ROOTS · ICLR Topic Flow</b><small>ICLR 2021-2025 on the 2025 ROOTS tree</small>")
t = t.replace("accepted papers", "papers").replace("All accepted papers", "All papers")
t = t.replace("NeurIPS", "ICLR").replace("ROOTS-Shift", "ROOTS")
for k_, v_ in (('__GR__', 'rho_growth26_27_vs_rating'), ('__GLO__', 'ci_g_lo'), ('__GHI__', 'ci_g_hi')):
    t = t.replace(k_, fmt2(PEN[v_]))
# years: the template counts 2021-2025, ICLR counts 2023-2027 (one pass so years do not shift twice)
t = re.sub(r"\b(2021|2022|2023|2024|2025)\b", lambda m: str(int(m.group(1)) + 2), t)
assert "NeurIPS" not in t

raw_b = gzip.compress(json.dumps(D, separators=(",", ":")).encode(), 9)
t = t.replace("__DATA__", base64.b64encode(raw_b).decode())
out = f"{REPO}/results/viewer/stacked.html"
open(out, "w").write(t)
print("wrote", out, round(len(t) / 1e6, 2), "MB |", len(nodes), "topics |", len(P), "papers | totals", D["tot"])
