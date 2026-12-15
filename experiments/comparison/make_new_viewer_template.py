"""Makes experiments/comparison/new_viewer_template.html from the atlas template (src/atlas_template.html).

The new viewer keeps everything the atlas has (canvas tree, 51 colour measures, search, suggestions, details,
insights, mobile layout) and adds:
  - a run switcher (baseline, w_sem 0.5, level-aware), each run with its own tree, descriptions and suggestions
  - a Compare tab in the side panel: the matching topic (or the same paper) in the other runs, side by side
  - an Experiments dashboard: overview, every metric, per-level charts, significance tests, tree overlap, notes
  - a Conference dashboard: data, stage run times, what costs points, fixable vs fatal criticism, critique heatmap
  - fixed phone layout, links to the report and GitHub (the old paper link no longer exists)
Run once after editing:  python experiments/comparison/make_new_viewer_template.py
"""
import os

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
SRC = os.path.join(ROOT, "src", "atlas_template.html")
OUT = os.path.join(ROOT, "experiments", "comparison", "new_viewer_template.html")
REPORT = "https://github.com/waqi786/roots/blob/main/report/ROOTS_progress_report.pdf"
GITHUB = "https://github.com/waqi786/roots"

t = open(SRC).read()
t = (t.replace("__NNODES__", "81,535").replace("__NPAPERS__", "40,768")
      .replace("__PAPER_URL__", "https://github.com/waqi786/roots/blob/main/paper/ROOTS_draft.pdf"))


def rep(old, new, count=1):
    global t
    n = t.count(old)
    assert n == count, (n, old[:80])
    t = t.replace(old, new)


# ------------------------------------------------------------------ title, paper links -> report
rep("<title>ROOTS - ICLR 2027 Research Atlas</title>", "<title>ROOTS - New Viewer: ICLR 2027 Research Atlas and Experiments</title>")
rep('href="https://github.com/waqi786/roots/blob/main/paper/ROOTS_draft.pdf" target="_blank" rel="noopener noreferrer">Read the ROOTS paper (draft)</a>',
    f'href="{REPORT}" target="_blank" rel="noopener noreferrer">Read the progress report (PDF)</a>')
rep('+ `<a class="rb paper" href="https://github.com/waqi786/roots/blob/main/paper/ROOTS_draft.pdf" target="_blank" rel="noopener noreferrer">Read the ROOTS paper</a></div></div>`;',
    f'+ `<button type="button" class="rb" data-dash="exp">Experiments dashboard</button><button type="button" class="rb" data-dash="conf">Conference insights</button><a class="rb paper" href="{REPORT}" target="_blank" rel="noopener noreferrer">Progress report</a></div></div>`;')

# ------------------------------------------------------------------ header: run switcher
rep('<div class="brand"><div class="logo"><i></i></div><div><h1>ROOTS</h1><small id="sub">ICLR 2027 Research Atlas</small></div></div>',
    '<div class="brand"><div class="logo"><i></i></div><div><h1>ROOTS</h1><small id="sub">ICLR 2027 Research Atlas</small></div></div>\n'
    '  <label class="runsel" title="Choose which run of the tree you are looking at"><i id="runDot"></i><select id="runSel"></select></label>')

# ------------------------------------------------------------------ resource bar
old_bar = t[t.index('<nav id="resbar"'):t.index("</nav>") + 6]
new_bar = f'''<nav id="resbar" aria-label="Guide, dashboards and report">
  <button type="button" class="rb primary" id="guideBtn" data-guide title="How to use this tool (?)"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2"><circle cx="12" cy="12" r="9"/><path d="M9.5 9.5a2.5 2.5 0 1 1 3.5 2.3c-.7.4-1 .9-1 1.7M12 17h.01"/></svg>How to use</button>
  <button type="button" class="rb hot" data-dash="exp" title="Baseline vs w_sem 0.5 vs level-aware: every number, chart and test"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M4 20V10M10 20V4M16 20v-7M22 20H2"/></svg>Experiments</button>
  <button type="button" class="rb" data-dash="conf" title="What the whole conference looks like: data, criticism, ratings, run times"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><rect x="3" y="3" width="7" height="7" rx="1.5"/><rect x="14" y="3" width="7" height="7" rx="1.5"/><rect x="3" y="14" width="7" height="7" rx="1.5"/><rect x="14" y="14" width="7" height="7" rx="1.5"/></svg>Conference insights</button>
  <span class="rnote" id="runNote"></span>
  <a class="rb paper" href="{REPORT}" target="_blank" rel="noopener noreferrer"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M14 3H6a2 2 0 0 0-2 2v14a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V9z"/><path d="M14 3v6h6M8 13h8M8 17h5"/></svg>Progress report</a>
  <a class="rb" href="{GITHUB}" target="_blank" rel="noopener noreferrer"><svg viewBox="0 0 24 24" fill="currentColor"><path d="M12 2a10 10 0 0 0-3.2 19.5c.5.1.7-.2.7-.5v-1.7c-2.8.6-3.4-1.3-3.4-1.3-.5-1.2-1.1-1.5-1.1-1.5-.9-.6.1-.6.1-.6 1 .1 1.5 1 1.5 1 .9 1.5 2.4 1.1 3 .8.1-.6.3-1.1.6-1.3-2.2-.3-4.6-1.1-4.6-5 0-1.1.4-2 1-2.7-.1-.3-.4-1.3.1-2.7 0 0 .8-.3 2.8 1a9.6 9.6 0 0 1 5 0c1.9-1.3 2.8-1 2.8-1 .5 1.4.2 2.4.1 2.7.6.7 1 1.6 1 2.7 0 3.9-2.4 4.7-4.6 5 .4.3.7.9.7 1.9V21c0 .3.2.6.7.5A10 10 0 0 0 12 2z"/></svg>GitHub</a>
  </nav>'''
t = t.replace(old_bar, new_bar)

# ------------------------------------------------------------------ guide text: mention runs and dashboards
rep("<h3>Suggestions</h3>", """<h3>Three runs, one viewer</h3>
      <ul>
        <li>Use the <b>run switcher</b> next to the logo: <b>Baseline</b> (w_sem 0.75), <b>w_sem 0.5</b> (a new tree with equal meaning and keyword weight) or the <b>Level-aware</b> prompt (same tree as the baseline, more general text higher up). The selected paper or topic follows you to the new run.</li>
        <li>The <b>Compare</b> tab in the side panel shows the matching topic in the other runs: same node when the tree is shared, otherwise the topic at the same level that shares the most papers (with its overlap).</li>
        <li><b>Experiments</b> opens every comparison number, per-level chart and significance test. <b>Conference insights</b> shows the data, what costs review points, fixable vs fatal criticism, a critique heatmap and the run times. All numbers come from the files in the GitHub repository.</li>
      </ul>
      <h3>Suggestions</h3>""")

# ------------------------------------------------------------------ dashboard dialog (before the data script)
DASH = '''<div id="dash" role="dialog" aria-modal="true" aria-labelledby="dtitle" aria-hidden="true">
  <div class="dbox">
    <div class="dhead"><div class="dlogo"></div><h2 id="dtitle">Experiments</h2>
      <button type="button" class="iconbtn" data-dclose title="Close (Esc)" aria-label="Close"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2"><path d="M6 6l12 12M18 6 6 18"/></svg></button></div>
    <div class="dtabs" id="dtabs"></div>
    <div class="dbody" id="dbody"></div>
  </div>
</div>
<div id="dtip"></div>
'''
rep('<script id="atlas-data" type="application/octet-stream">__DATA__</script>', DASH + "__BLOBS__")

# ------------------------------------------------------------------ loader: shared blob + the chosen run + extras
old_loader = t[t.index("let DATA = null;"):t.index("function START() {")]
new_loader = r'''let DATA = null;
const RUN_IDS = ["baseline", "w_sem_0.5", "level_aware"];
const RUN_NAME = {"baseline": "Baseline (w_sem 0.75)", "w_sem_0.5": "w_sem 0.5", "level_aware": "Level-aware prompt"};
const RUN_COL = {"baseline": "#1f5fbf", "w_sem_0.5": "#e89a1c", "level_aware": "#0f6b38"};
let RUN = "baseline";
try { const u = new URLSearchParams(location.search).get("run"); if (RUN_IDS.includes(u)) RUN = u; else { const s = localStorage.getItem("roots-run"); if (RUN_IDS.includes(s)) RUN = s; } } catch (e) {}
async function unblob(id) {
  const el = document.getElementById(id); const b64 = el.textContent.trim();
  let blob;
  try { blob = await (await fetch("data:application/octet-stream;base64," + b64)).blob(); }
  catch (_) { const bin = atob(b64), u = new Uint8Array(bin.length); for (let i = 0; i < bin.length; i++) u[i] = bin.charCodeAt(i); blob = new Blob([u]); }
  return JSON.parse(await new Response(blob.stream().pipeThrough(new DecompressionStream("gzip"))).text());
}
window.ROOTS_OTHER = {};
const CMP_KEYS = ["avg_rating", "calibrated_rating", "entail_min", "faithfulness", "outsider_fit", "specificity_gap", "withdrawn_rate", "var_rating", "raise_signal"];                    // other runs, decoded only when the Compare tab needs them
window.ROOTS_RUN = async function (r) {
  if (r === RUN) return null;
  if (!window.ROOTS_OTHER[r]) window.ROOTS_OTHER[r] = unblob("blob-" + r).then(x => {
    const sc = {}, LS = window.ROOTS_LEAFSC || {};
    for (const k of CMP_KEYS) { if (!x.sc[k]) continue;
      sc[k] = (x.sc_full && x.sc_full.includes(k)) ? x.sc[k] : (LS[k] || new Array(x.par.length - x.sc[k].length).fill(null)).concat(x.sc[k]); }
    return {par: x.par, lev: x.lev, label: x.label, np: x.np, sc}; });
  return window.ROOTS_OTHER[r];
};
(async function () {
  try {
    document.querySelector("#loading>div").lastChild.textContent = "Loading ROOTS (" + RUN_NAME[RUN] + "): 81,535 nodes ...";
    const [sh, ru, ex] = await Promise.all([unblob("blob-shared"), unblob("blob-" + RUN), unblob("blob-extra")]);
    const n = sh.leaf_label.length, M = ru.par.length;
    const sc = {};
    for (const k of Object.keys(ru.sc)) sc[k] = (ru.sc_full && ru.sc_full.includes(k)) ? ru.sc[k] : sh.leaf_sc[k].concat(ru.sc[k]);
    const id = new Array(M); for (let i = 0; i < M; i++) id[i] = i;
    DATA = {meta: ru.meta, id, par: ru.par, lev: ru.lev, np: ru.np, label: sh.leaf_label.concat(ru.label), text: sh.leaf_text.concat(ru.text), sc, sug: ru.sug};
    window.ROOTS_LEAFSC = sh.leaf_sc;
    window.CMP = sh.cmp || {}; window.EXTRA = ex; window.ROOTS_N = n;
    START();
  } catch (e) {
    document.getElementById("loading").innerHTML = "<div style='max-width:520px;text-align:center'>Could not load the viewer (" + String(e) + ").<br>Please open this file in a recent Chrome, Edge, Safari or Firefox.</div>";
  }
})();
'''
t = t.replace(old_loader, new_loader)

# ------------------------------------------------------------------ inside START: Compare tab
rep('<button data-t="ins" class="${S.tab === "ins" ? "on" : ""}">Insights</button></div>`;',
    '<button data-t="ins" class="${S.tab === "ins" ? "on" : ""}">Insights</button><button data-t="cmp" class="${S.tab === "cmp" ? "on" : ""}">Compare</button></div>`;')
rep('''  $("pb").innerHTML = S.tab === "sug" ? renderSuggestions(i) : S.tab === "ins" ? renderInsights(i) : renderDetails(i);''',
    '''  $("pb").innerHTML = S.tab === "sug" ? renderSuggestions(i) : S.tab === "ins" ? renderInsights(i) : S.tab === "cmp" ? renderCompareShell(i) : renderDetails(i);
  if (S.tab === "cmp") fillCompare(i);''')

COMPARE_JS = r'''
/* ======================= compare tab (other runs) ======================= */
const EX = window.EXTRA || {}, NPAP = window.ROOTS_N || 0;
function matchIn(r, i) {                      // node of run r that matches node i of this run, and the paper overlap
  if (i < NPAP) return {i, j: 1, how: "same paper"};
  if (EX.md5[r] === EX.md5[RUN]) return {i, j: 1, how: "same tree, same node"};
  const m = EX.maps[RUN + "|" + r]; if (!m) return null;
  const k = i - NPAP, to = m.to[k];
  return to < 0 ? null : {i: to, j: m.j[k], how: "largest paper overlap at the same level"};
}
const CMP_ROWS = [["avg_rating", "Mean review rating", "higher"], ["calibrated_rating", "Tree-calibrated rating", "higher"],
  ["entail_min", "Entailment by both children", "higher"], ["faithfulness", "Description fits its papers", "higher"],
  ["outsider_fit", "Also fits a nearby outsider", "lower"], ["specificity_gap", "Specificity gap", "higher"],
  ["withdrawn_rate", "Withdrawn share", "lower"], ["var_rating", "Reviewer disagreement", "lower"], ["raise_signal", "Score raised after rebuttal", "higher"]];
function renderCompareShell(i) {
  return `<div class="cmpintro">${isPaper(i) ? "This paper is the same in every run, but it sits in a different place in each tree. Below, its <b>topic 3 steps up</b> is compared across the three runs." : "The same topic in all three runs. Baseline and level-aware share the tree, so the same node is used; in w_sem 0.5 it is the topic at the same level that shares the most papers."}</div>`
    + `<div class="cmpload"><div class="sp"></div>Loading the other two runs ...</div>`;
}
function vfmt(k, v) { if (v == null) return "n/a"; return /withdrawn|raise/.test(k) ? (100 * v).toFixed(1) + "%" : v.toFixed(3); }
async function fillCompare(i) {
  let others;
  try { others = await Promise.all(RUN_IDS.map(r => r === RUN ? null : window.ROOTS_RUN(r))); }
  catch (e) { const L = document.querySelector(".cmpload"); if (L) L.innerHTML = "Could not load the other runs (" + esc(String(e)) + ")."; return; }
  if (S.sel !== i || S.tab !== "cmp") return;
  const O = {}; RUN_IDS.forEach((r, k) => O[r] = others[k]);
  const lab = (r, v) => r === RUN ? D.label[v] : (v < NPAP ? D.label[v] : O[r].label[v - NPAP] || "");
  const P = r => r === RUN ? par : O[r].par;
  const val = (r, k, v) => { if (v < 0) return null; const x = r === RUN ? valOf(v, k) : (O[r].sc[k] ? O[r].sc[k][v] : null); return (typeof x === "number" && isFinite(x)) ? x : null; };
  const npOf = (r, v) => r === RUN ? D.np[v] : O[r].np[v];
  const levOf = (r, v) => r === RUN ? D.lev[v] : O[r].lev[v];
  const up = (r, v, s) => { let u = v; for (let k = 0; k < s && P(r)[u] >= 0; k++) u = P(r)[u]; return u; };
  // the node compared in each run
  const cols = RUN_IDS.map(r => {
    if (isPaper(i)) { const t = up(r, i, 3); return {r, v: t, how: "3 steps above this paper", j: null}; }
    const mt = matchIn(r, i); return mt ? {r, v: mt.i, how: r === RUN ? "you are here" : mt.how, j: mt.j} : {r, v: -1, how: "no topic at this level", j: null};
  });
  // scoreboard
  const wins = {}; RUN_IDS.forEach(r => wins[r] = 0); let counted = 0;
  let sb = `<div class="sbhead"><span></span>${cols.map(c => `<span style="--rc:${RUN_COL[c.r]}"><i></i>${esc(({"baseline": "Base", "w_sem_0.5": "w 0.5", "level_aware": "Level"})[c.r])}</span>`).join("")}</div>`;
  for (const [k, name, better] of CMP_ROWS) {
    const vs = cols.map(c => val(c.r, k, c.v)); const ok = vs.filter(x => x !== null); if (!ok.length) continue;
    const mn = Math.min(...ok), mx = Math.max(...ok), best = ok.length > 1 && mx !== mn ? (better === "lower" ? mn : mx) : null;
    if (best !== null) { counted++; cols.forEach((c, q) => { if (vs[q] === best) wins[c.r]++; }); }
    const lo = Math.min(0, mn), hi = Math.max(mx, 1e-9);
    sb += `<div class="sbrow"><div class="sbn">${esc(name)}<em>${better === "lower" ? "lower is better" : "higher is better"}</em></div>` + cols.map((c, q) => {
      const v = vs[q], w = v === null ? 0 : Math.max(4, 100 * (v - lo) / ((hi - lo) || 1)), isB = v !== null && v === best;
      const d = (v !== null && vs[RUN_IDS.indexOf(RUN)] !== null && c.r !== RUN) ? v - vs[RUN_IDS.indexOf(RUN)] : null;
      return `<div class="sbc${isB ? " best" : ""}" style="--rc:${RUN_COL[c.r]}"><div class="sbv">${isB ? "&#9733; " : ""}${vfmt(k, v)}${d !== null && Math.abs(d) > 1e-9 ? `<small class="${(better === "lower" ? d < 0 : d > 0) ? "up" : "down"}">${d > 0 ? "+" : ""}${/withdrawn|raise/.test(k) ? (100 * d).toFixed(1) + " pts" : d.toFixed(3)}</small>` : ""}</div><div class="sbbar"><i style="width:${w}%"></i></div></div>`; }).join("") + `</div>`;
  }
  const lead = RUN_IDS.slice().sort((a, b) => wins[b] - wins[a]);
  const champ = counted ? `<div class="sbwin">${lead.map(r => `<span style="--rc:${RUN_COL[r]}"><i></i><b>${wins[r]}</b>/${counted} best · ${esc(({"baseline": "Baseline", "w_sem_0.5": "w_sem 0.5", "level_aware": "Level-aware"})[r])}</span>`).join("")}</div>` : "";
  // cards
  const cards = cols.map(c => {
    if (c.v < 0) return `<div class="cmpcard" style="--rc:${RUN_COL[c.r]}"><div class="cmph"><i></i>${esc(RUN_NAME[c.r])}</div><div class="cmpm">No topic at this level in this run.</div></div>`;
    return `<div class="cmpcard${c.r === RUN ? " here" : ""}" style="--rc:${RUN_COL[c.r]}"><div class="cmph"><i></i>${esc(RUN_NAME[c.r])}${c.r === RUN ? '<span class="youare">current</span>' : ""}</div>`
      + `<div class="cmpchips"><span>level <b>${levOf(c.r, c.v)}</b></span><span><b>${(npOf(c.r, c.v) || 0).toLocaleString()}</b> papers</span>${c.j != null && c.j < 1 ? `<span>overlap <b>${(100 * c.j).toFixed(0)}%</b></span>` : ""}<span>${esc(c.how)}</span></div>`
      + `<div class="cmpt">${esc(lab(c.r, c.v))}</div>`
      + (c.r !== RUN ? `<button type="button" class="rb primary cmpgo" data-run="${c.r}" data-node="${isPaper(i) ? i : c.v}">Open in ${esc(RUN_NAME[c.r])} &#8599;</button>` : "") + `</div>`;
  }).join("");
  let ph = "";
  if (isPaper(i)) ph = `<div class="sec n">This paper (same in every run)</div><div class="cmpchips big">` + [["avg_rating", "mean rating"], ["var_rating", "disagreement"], ["withdrawn_rate", "withdrawn"], ["raise_signal", "score raised"]]
    .map(([k, n]) => `<span><b>${vfmt(k, valOf(i, k))}</b> ${n}</span>`).join("") + `</div>`;
  const L = document.querySelector(".cmpload"); if (!L) return;
  L.outerHTML = ph + `<div class="sec n">Scoreboard${isPaper(i) ? " of its topics" : ""}</div>${champ}<div class="sb">${sb}</div>`
    + `<div class="ins-note">&#9733; and green = best of the three. Small numbers = difference from the run you are viewing (green = better). Description scores are from stage s05.</div>`
    + `<div class="sec n">The ${isPaper(i) ? "topics" : "topic"} in each run</div><div class="cmpgrid">${cards}</div>`;
}
$("pb").addEventListener("click", e => { const b = e.target.closest(".cmpgo"); if (!b) return; e.stopPropagation(); goRun(b.dataset.run, +b.dataset.node); }, true);
function goRun(r, node) {
  try { localStorage.setItem("roots-run", r); } catch (e) {}
  const u = location.pathname + "?run=" + encodeURIComponent(r) + (node >= 0 ? "#node=" + node : "");
  document.getElementById("loading") || document.body.insertAdjacentHTML("afterbegin", `<div id="loading"><div><div class="sp"></div>Opening ${esc(RUN_NAME[r])} ...</div></div>`);
  location.href = u;
}
const RUN_SHORT = {"baseline": "Baseline", "w_sem_0.5": "w_sem 0.5", "level_aware": "Level-aware"};
const rs = $("runSel"); rs.innerHTML = RUN_IDS.map(r => `<option value="${r}" title="${esc(RUN_NAME[r])}">${esc(RUN_SHORT[r])}</option>`).join(""); rs.value = RUN;
$("runDot").style.background = RUN_COL[RUN];
rs.onchange = () => { const r = rs.value; let node = -1; if (S.sel >= 0) { const mt = matchIn(r, S.sel); node = mt ? mt.i : -1; } goRun(r, node); };
$("runNote").innerHTML = `Viewing <b style="color:${RUN_COL[RUN]}">${esc(RUN_NAME[RUN])}</b>` + (EX.status && EX.status[RUN] ? ` &middot; ${esc(EX.status[RUN])}` : "");
window.ROOTS_SELECT = id => { select(+id, {frame: true}); };
'''
rep("/* ======================= search ======================= */", COMPARE_JS + "\n/* ======================= search ======================= */")
rep('$("sub").textContent = `${M.n_papers.toLocaleString()} papers · 51 metrics`;',
    '$("sub").textContent = `${M.n_papers.toLocaleString()} papers · ${KEYS.length} metrics · 3 runs`;')

# ------------------------------------------------------------------ CSS
CSS = r'''
/* ================= new viewer: run switcher, compare tab, dashboards ================= */
.runsel{position:relative;display:flex;align-items:center;flex:none}
.runsel i{position:absolute;left:10px;width:10px;height:10px;border-radius:50%;box-shadow:0 0 0 2px var(--panel),0 0 0 3.5px rgba(0,0,0,.25);pointer-events:none}
.runsel select{height:34px;padding:0 10px 0 28px;font-weight:700;border:1.5px solid var(--line2);background:var(--panel);max-width:210px}
.rb.hot{border-color:var(--accent);color:var(--accent)}
.cmpgrid{display:grid;gap:10px}
.cmpcard{border:1px solid var(--line);border-left:5px solid var(--rc);border-radius:14px;padding:10px 12px;background:var(--panel)}
.cmpcard.here{background:var(--soft)}
.cmph{display:flex;align-items:center;gap:8px;font-weight:750;font-size:12.5px;margin-bottom:6px}
.cmph i{width:10px;height:10px;border-radius:50%;background:var(--rc)}
.youare{margin-left:auto;font-size:10.5px;font-weight:700;text-transform:uppercase;letter-spacing:.5px;color:var(--muted);border:1px solid var(--line2);border-radius:99px;padding:1px 8px}
.cmpt{font-size:13px;line-height:1.5;margin:4px 0 8px;overflow-wrap:anywhere}
.cmpm{font-size:12px;color:var(--muted);margin-bottom:4px}
.cmpp{font-size:12.3px;line-height:1.45;border-left:3px solid var(--rc);padding:3px 8px;margin:5px 0;background:var(--soft);border-radius:0 8px 8px 0}
table.cmptab{width:100%;border-collapse:collapse;font-size:12.3px;margin:2px 0 8px}
table.cmptab td{padding:4px 2px;border-bottom:1px solid var(--line)} table.cmptab td:last-child{text-align:right;font-family:var(--mono);font-weight:700}
.cmpgo{margin-top:2px}
.cmpwait{display:flex;align-items:center;gap:10px;color:var(--muted);font-size:12.5px;padding:6px 0}
.cmpwait .sp{width:18px;height:18px;border-radius:50%;border:2.5px solid var(--line);border-top-color:var(--rc);animation:sp 1s linear infinite}
table.cmpall{width:100%;border-collapse:collapse;font-size:12.3px}
table.cmpall th{font-size:11px;text-align:right;padding:4px 3px;font-weight:750}
table.cmpall td{padding:5px 3px;border-bottom:1px solid var(--line);text-align:right;font-family:var(--mono)}
table.cmpall td:first-child{text-align:left;font-family:inherit}
table.cmpall td.best{color:var(--up);font-weight:800;background:var(--up-soft)}
.cmpintro{font-size:12.8px;color:var(--muted);line-height:1.55;margin:2px 0 8px}
.cmpload{display:flex;align-items:center;gap:10px;color:var(--muted);font-size:13px;padding:14px;border:1.5px dashed var(--line2);border-radius:12px}
.cmpload .sp{width:18px;height:18px;border-radius:50%;border:2.5px solid var(--line);border-top-color:var(--accent);animation:sp 1s linear infinite}
.sb{border:1px solid var(--line);border-radius:14px;overflow:hidden;background:var(--panel)}
.sbhead,.sbrow{display:grid;grid-template-columns:minmax(0,1.25fr) repeat(3,minmax(0,1fr));gap:6px;align-items:center;padding:7px 9px}
.sbhead{background:var(--soft2);font-size:11px;font-weight:800;text-transform:uppercase;letter-spacing:.3px}
.sbhead span{display:flex;align-items:center;gap:4px;min-width:0;line-height:1.2;font-size:10.5px;overflow-wrap:anywhere}
.sbhead i,.sbwin i{width:9px;height:9px;border-radius:50%;background:var(--rc);flex:none}
.sbrow{border-top:1px solid var(--line)}
.sbrow:hover{background:var(--soft)}
.sbn{font-size:12px;font-weight:650;line-height:1.3;min-width:0}
.sbn em{display:block;font-style:normal;font-size:10.5px;color:var(--dim);font-weight:500}
.sbc{min-width:0;border-radius:8px;padding:3px 5px}
.sbc.best{background:var(--up-soft);box-shadow:inset 0 0 0 1.5px color-mix(in srgb,var(--up) 45%,transparent)}
.sbv{font:700 11.5px var(--mono);overflow-wrap:anywhere;line-height:1.3}
.sbc.best .sbv{color:var(--up)}
.sbv small{display:block;font-size:10px;font-weight:700}
.sbv small.up{color:var(--up)} .sbv small.down{color:var(--down)}
.sbbar{height:6px;border-radius:9px;background:var(--soft2);margin-top:3px;overflow:hidden}
.sbbar i{display:block;height:100%;border-radius:9px;background:var(--rc);border:1px solid rgba(0,0,0,.25)}
.sbwin{display:flex;flex-wrap:wrap;gap:6px;margin:0 0 8px}
.sbwin span{display:flex;align-items:center;gap:6px;font-size:12px;border:1px solid var(--line);border-left:4px solid var(--rc);border-radius:9px;padding:4px 9px;background:var(--panel)}
.cmpchips{display:flex;flex-wrap:wrap;gap:5px;margin:2px 0 6px}
.cmpchips span{font-size:11.5px;border:1px solid var(--line);border-radius:99px;padding:1px 9px;color:var(--muted);background:var(--panel)}
.cmpchips span b{color:var(--text)}
.cmpchips.big span{font-size:12.5px;padding:3px 11px}
#dash{position:fixed;inset:0;z-index:210;display:none;align-items:center;justify-content:center;background:rgba(15,23,42,.58);padding:14px;backdrop-filter:blur(3px)}
#dash.on{display:flex}
.dbox{background:var(--panel);color:var(--text);border:1px solid var(--line);border-radius:18px;box-shadow:var(--shadow);width:100%;max-width:1180px;height:min(900px,calc(100dvh - 28px));display:flex;flex-direction:column;min-height:0;overflow:hidden;animation:fadeUp .25s ease both}
.dhead{display:flex;align-items:center;gap:12px;padding:14px 18px;border-bottom:1px solid var(--line);background:linear-gradient(90deg,var(--accent-soft),transparent)}
.dlogo{width:26px;height:26px;border-radius:8px;background:conic-gradient(from 200deg,#1f5fbf,#e89a1c,#0f6b38,#1f5fbf)}
.dhead h2{margin:0;font-size:17px;font-weight:800;letter-spacing:-.2px;flex:1}
.dtabs{display:flex;gap:4px;padding:6px 14px 0;border-bottom:1px solid var(--line);overflow-x:auto;scrollbar-width:none;flex:none}
.dtabs::-webkit-scrollbar{display:none}
.dtabs button{border:0;background:none;padding:9px 13px 10px;font-weight:650;font-size:13px;color:var(--muted);cursor:pointer;border-bottom:2.5px solid transparent;white-space:nowrap}
.dtabs button.on{color:var(--accent);border-bottom-color:var(--accent)}
.dbody{overflow:auto;padding:16px 18px 26px;min-height:0;flex:1}
.dbody>*{animation:fadeUp .3s ease both}
.dlead{font-size:13.5px;color:var(--muted);margin:0 0 14px;line-height:1.55;max-width:900px}
.kpis{display:grid;grid-template-columns:repeat(auto-fit,minmax(190px,1fr));gap:10px;margin-bottom:16px}
.kpi{border:1px solid var(--line);border-radius:14px;padding:12px 14px;background:var(--soft);position:relative;overflow:hidden}
.kpi::before{content:"";position:absolute;left:0;top:0;bottom:0;width:4px;background:var(--kc,var(--accent))}
.kpi .k{font-size:11px;font-weight:750;text-transform:uppercase;letter-spacing:.6px;color:var(--muted)}
.kpi .v{font:800 24px var(--mono);letter-spacing:-.5px;margin:4px 0 2px}
.kpi .s{font-size:12px;color:var(--muted);line-height:1.4}
.runcards{display:grid;grid-template-columns:repeat(auto-fit,minmax(260px,1fr));gap:12px;margin-bottom:16px}
.runcard{border:1px solid var(--line);border-top:5px solid var(--rc);border-radius:14px;padding:12px 14px;background:var(--panel)}
.runcard h4{margin:0 0 4px;font-size:14px;display:flex;align-items:center;gap:8px}
.runcard h4 i{width:11px;height:11px;border-radius:50%;background:var(--rc)}
.runcard p{margin:4px 0;font-size:12.6px;color:var(--muted);line-height:1.5}
.runcard .st{display:inline-block;font-size:11px;font-weight:700;border-radius:99px;padding:2px 9px;margin-top:4px;background:var(--soft2)}
.verdict{border:1px solid var(--line);border-radius:14px;padding:12px 16px;margin:0 0 14px;background:var(--soft)}
.verdict h4{margin:0 0 6px;font-size:12px;letter-spacing:.06em;text-transform:uppercase;color:var(--accent)}
.verdict p{margin:5px 0;font-size:13.3px;line-height:1.55}
.dgrid{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,470px),1fr));gap:14px}
.dcard{border:1px solid var(--line);border-radius:14px;padding:12px 14px 10px;background:var(--panel);min-width:0}
.dcard h4{margin:0 0 2px;font-size:13.5px;font-weight:750}
.dcard .sub{font-size:12px;color:var(--muted);margin-bottom:6px;line-height:1.45}
.dcard svg{width:100%;height:auto;display:block}
.dleg{display:flex;flex-wrap:wrap;gap:12px;font-size:12px;margin:4px 0 0}
.dleg span{display:flex;align-items:center;gap:6px}
.dleg i{width:12px;height:12px;border-radius:3px;border:1.5px solid #000}
.tblwrap{overflow:auto;border:1px solid var(--line);border-radius:12px;max-height:62vh}
table.dt{border-collapse:collapse;width:100%;font-size:12.8px;min-width:720px}
table.dt th{position:sticky;top:0;background:var(--soft2);text-align:left;padding:8px 10px;font-size:11.5px;text-transform:uppercase;letter-spacing:.4px;color:var(--muted);z-index:1;border-bottom:1px solid var(--line2)}
table.dt td{padding:7px 10px;border-bottom:1px solid var(--line);vertical-align:top}
table.dt td.n{text-align:right;font-family:var(--mono);white-space:nowrap}
table.dt td.best{background:var(--up-soft);color:var(--up);font-weight:800}
table.dt td.bad{color:var(--down);font-weight:700}
table.dt tr.grp td{background:var(--soft);font-weight:800;font-size:11.5px;text-transform:uppercase;letter-spacing:.5px;color:var(--accent)}
.tsrc{font-size:11px;color:var(--dim);font-family:var(--mono)}
.fbox{display:flex;flex-wrap:wrap;gap:8px;margin:0 0 12px}
.fbox input{flex:1 1 240px;height:36px;border-radius:10px;border:1.5px solid var(--line2);background:var(--panel);padding:0 12px;outline:none}
.fbox input:focus{border-color:var(--accent)}
.note{border-left:4px solid var(--base);background:var(--base-soft);border-radius:0 12px 12px 0;padding:10px 14px;margin:10px 0;font-size:13px;line-height:1.55}
.note.bad{border-left-color:var(--down);background:var(--down-soft)}
.note.good{border-left-color:var(--up);background:var(--up-soft)}
.note b{font-variant-numeric:tabular-nums}
.hm{overflow:auto}
.hm table{border-collapse:separate;border-spacing:2px;font-size:11.5px}
.hm td.c{width:30px;height:24px;border-radius:4px;text-align:center;font-weight:800;cursor:default;font-size:10px}
.hm td.l{white-space:nowrap;padding-right:8px;font-weight:600;cursor:pointer;color:var(--text)}
.hm td.l:hover{color:var(--accent);text-decoration:underline}
.hm th{writing-mode:vertical-rl;transform:rotate(180deg);font-weight:650;font-size:11px;padding:4px 0;color:var(--muted);height:110px;text-align:left}
.hm th.sep,.hm td.sep{border-left:3px solid var(--text)}
#dtip{position:fixed;z-index:400;pointer-events:none;background:#0f172a;color:#fff;font-size:12px;line-height:1.5;padding:8px 10px;border-radius:9px;opacity:0;transition:opacity .12s;max-width:340px;box-shadow:var(--shadow)}
.pill2{display:inline-block;font-size:11px;font-weight:700;border-radius:99px;padding:1px 8px;background:var(--soft2);color:var(--muted)}
.dcard.wide{grid-column:1/-1}
table.atab{min-width:560px}
table.atab td{vertical-align:middle}
table.atab td.l{font-weight:600;cursor:pointer;line-height:1.35}
table.atab td.l:hover{color:var(--accent);text-decoration:underline}
table.atab td.bc{width:34%;min-width:170px}
.ab{position:relative;height:20px;border-radius:6px;background:var(--soft)}
.ab .ci{position:absolute;top:9px;height:2.5px;background:var(--text);border-radius:2px}
.ab .pt{position:absolute;top:3px;width:14px;height:14px;margin-left:-7px;border-radius:50%;border:1.5px solid #000}
.ab .ref{position:absolute;top:-2px;bottom:-2px;border-left:2px dashed var(--text)}
.dif.up{color:var(--down);font-weight:800} .dif.dn{color:var(--up);font-weight:800}
@media (max-width:640px){table.atab{min-width:0;font-size:12px} table.atab th:nth-child(2),table.atab td:nth-child(2){display:none} table.atab th,table.atab td{padding:6px 5px} table.atab td.bc{min-width:84px;width:30%} table.atab th{font-size:10px;letter-spacing:.2px}}
@media (max-width:760px){
  .dbox{height:calc(100dvh - 10px);border-radius:14px}
  #dash{padding:5px}
  .dbody{padding:12px 12px 22px}
  .kpi .v{font-size:20px}
  .runsel select{max-width:150px;font-size:12px}
}
/* phones: header in three rows: logo + run, search, tools */
@media (orientation:portrait) and (max-width:1024px){
  header{grid-template-columns:auto minmax(0,1fr)}
  .runsel{grid-column:2;justify-self:start}
  .runsel select{max-width:min(240px,62vw)}
  .search{grid-column:1/-1;order:0}
}
@media (max-width:760px) and (orientation:landscape){ #app{grid-template-rows:auto auto minmax(0,1fr)} }
/* desktop and laptop: the header never runs off the right edge */
header{min-width:0;overflow:hidden}
.tools{flex:0 1 auto;min-width:0;overflow-x:auto;overflow-y:hidden;scrollbar-width:none}
.tools::-webkit-scrollbar{display:none}
.tools>*{flex:none}
.search{min-width:150px}
@media (min-width:861px){
  .search{flex:1 1 clamp(170px,18vw,300px);max-width:300px;min-width:150px}
  #metric{width:clamp(150px,15vw,280px);max-width:280px}
}
@media (max-width:1500px){ .brand small{display:none} .runsel select{max-width:175px} }
@media (max-width:1350px){ .field span{display:none} .resetbtn{padding:0 10px} .seg button{padding:5px 8px} }
@media (max-width:1180px){ .brand>div:last-child{display:none} .runsel select{max-width:150px} #metric{width:clamp(130px,14vw,200px)} }
'''
rep("</style>\n</head>", CSS + "</style>\n</head>")

# ------------------------------------------------------------------ dashboards (plain script after START)
DASH_JS = open(os.path.join(ROOT, "experiments", "comparison", "new_viewer_dashboards.js")).read()
rep("</body>\n</html>", "<script>\n" + DASH_JS + "\n</script>\n</body>\n</html>")

open(OUT, "w").write(t)
print("wrote", OUT, len(t))
