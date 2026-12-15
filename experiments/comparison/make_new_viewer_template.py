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
rep("</main>\n</div>", "</main>\n<section id=\"allview\" aria-label=\"All three runs side by side\"></section>\n</div>")

# ------------------------------------------------------------------ loader: shared blob + the chosen run + extras
old_loader = t[t.index("let DATA = null;"):t.index("function START() {")]
new_loader = r'''let DATA = null;
const RUN_IDS = ["baseline", "w_sem_0.5", "level_aware"];
const RUN_NAME = {"baseline": "Baseline (w_sem 0.75)", "w_sem_0.5": "w_sem 0.5", "level_aware": "Level-aware prompt"};
const RUN_COL = {"baseline": "#1f5fbf", "w_sem_0.5": "#e89a1c", "level_aware": "#0f6b38"};
let RUN = "baseline";
try { const u = new URLSearchParams(location.search).get("run"); if (RUN_IDS.includes(u) || u === "all") RUN = u; else { const s = localStorage.getItem("roots-run"); if (RUN_IDS.includes(s)) RUN = s; } } catch (e) {}
async function unblob(id) {
  const el = document.getElementById(id); const b64 = el.textContent.trim();
  let blob;
  try { blob = await (await fetch("data:application/octet-stream;base64," + b64)).blob(); }
  catch (_) { const bin = atob(b64), u = new Uint8Array(bin.length); for (let i = 0; i < bin.length; i++) u[i] = bin.charCodeAt(i); blob = new Blob([u]); }
  return JSON.parse(await new Response(blob.stream().pipeThrough(new DecompressionStream("gzip"))).text());
}
window.ROOTS_OTHER = {};                    // other runs, decoded only when the Compare tab needs them
window.ROOTS_RUN = async function (r) {
  if (r === RUN) return null;
  if (!window.ROOTS_OTHER[r]) window.ROOTS_OTHER[r] = Promise.resolve(window.ROOTS_LEAFSC_P).then(() => unblob("blob-" + r)).then(x => {
    const sc = {}, LS = window.ROOTS_LEAFSC || {};
    for (const k of ["avg_rating", "entail_min", "faithfulness", "outsider_fit", "specificity_gap", "withdrawn_rate", "var_rating", "log2_papers"]) {
      if (!x.sc[k]) continue; sc[k] = (x.sc_full && x.sc_full.includes(k)) ? x.sc[k] : (LS[k] || new Array(x.par.length - x.sc[k].length).fill(null)).concat(x.sc[k]); }
    return {par: x.par, lev: x.lev, label: x.label, np: x.np, sc}; });
  return window.ROOTS_OTHER[r];
};
(async function () {
  try {
    if (RUN === "all") {
      document.querySelector("#loading>div").lastChild.textContent = "Loading all three ROOTS runs ...";
      const [sh, ex] = await Promise.all([unblob("blob-shared"), unblob("blob-extra")]);
      window.ROOTS_LEAFSC = sh.leaf_sc; window.EXTRA = ex; window.CMP = sh.cmp || {};
      const R3 = {}; for (const r of RUN_IDS) { document.querySelector("#loading>div").lastChild.textContent = "Loading " + RUN_NAME[r] + " ..."; R3[r] = await window.ROOTS_RUN(r); }
      START_ALL(R3, sh); return;
    }
    document.querySelector("#loading>div").lastChild.textContent = "Loading ROOTS (" + RUN_NAME[RUN] + "): 81,535 nodes ...";
    const [sh, ru, ex] = await Promise.all([unblob("blob-shared"), unblob("blob-" + RUN), unblob("blob-extra")]);
    window.ROOTS_LEAFSC = sh.leaf_sc;
    const n = sh.leaf_label.length, M = ru.par.length;
    const sc = {};
    for (const k of Object.keys(ru.sc)) sc[k] = (ru.sc_full && ru.sc_full.includes(k)) ? ru.sc[k] : sh.leaf_sc[k].concat(ru.sc[k]);
    const id = new Array(M); for (let i = 0; i < M; i++) id[i] = i;
    DATA = {meta: ru.meta, id, par: ru.par, lev: ru.lev, np: ru.np, label: sh.leaf_label.concat(ru.label), text: sh.leaf_text.concat(ru.text), sc, sug: ru.sug};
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
function renderCompareShell(i) {
  const others = RUN_IDS.filter(r => r !== RUN);
  let h = `<div class="ins-intro">The same ${isPaper(i) ? "paper" : "topic"} in the other runs. ${isPaper(i) ? "A paper is the same in every run; its place in the tree can differ." : "When two runs share a tree (baseline and level-aware) the same node is shown; otherwise the topic at the same level that shares the most papers."}</div>`;
  h += `<div class="cmpgrid">` + cmpCard(RUN, i, {i, j: 1, how: "you are here"}, true) + others.map(r => `<div class="cmpcard loading" id="cmp-${r}" style="--rc:${RUN_COL[r]}"><div class="cmph"><i></i>${esc(RUN_NAME[r])}</div><div class="cmpwait"><div class="sp"></div>Loading this run ...</div></div>`).join("") + `</div>`;
  h += `<div class="ins-note">Scores: mean rating of the papers, entailment by both children, faithfulness to member papers, and outsider fit (how often the text also fits a nearby non-member; lower is better). Description scores come from stage s05.</div>`;
  return h;
}
function cmpRow(k, name, vals, lowerBetter) {
  const nums = vals.map(v => (typeof v === "number" && isFinite(v)) ? v : null), ok = nums.filter(v => v !== null);
  const best = ok.length > 1 ? (lowerBetter ? Math.min(...ok) : Math.max(...ok)) : null;
  return `<tr><td>${esc(name)}</td>` + nums.map(v => `<td class="${v !== null && v === best && ok.length > 1 && Math.min(...ok) !== Math.max(...ok) ? "best" : ""}">${v === null ? "n/a" : v.toFixed(3)}</td>`).join("") + `</tr>`;
}
function cmpCard(r, i, mt, here, O) {
  const lab = here ? D.label[i] : O.label[i - NPAP] || "";
  const sc = k => here ? valOf(i, k) : (O.sc[k] ? O.sc[k][i] : null);
  const np_ = here ? D.np[i] : O.np[i];
  let h = `<div class="cmpcard${here ? " here" : ""}" style="--rc:${RUN_COL[r]}"><div class="cmph"><i></i>${esc(RUN_NAME[r])}${here ? '<span class="youare">current</span>' : ""}</div>`;
  if (isPaper(i)) {
    const P = here ? par : O.par, path = []; for (let v = P[i]; v >= 0 && path.length < 40; v = P[v]) path.push(v);
    const lv = path.length;
    const pick = [2, 5, 8].filter(s => s < lv).map(s => path[s]);
    h += `<div class="cmpt">${esc(cut(D.label[i], 140))}</div><div class="cmpm">Its topics in this run (2, 5 and 8 steps up):</div>`
      + pick.map(v => `<div class="cmpp">${esc(cut(here ? D.label[v] : O.label[v - NPAP], 150))}</div>`).join("");
  } else {
    h += `<div class="cmpm">${mt.how}${mt.j < 1 ? ` &middot; overlap <b>${(100 * mt.j).toFixed(0)}%</b> (Jaccard ${mt.j.toFixed(2)})` : ""} &middot; <b>${(np_ || 0).toLocaleString()}</b> papers</div><div class="cmpt">${esc(lab)}</div>`;
    h += `<table class="cmptab"><tr><td>Mean rating</td><td>${f3(sc("avg_rating"))}</td></tr><tr><td>Entailment (both children)</td><td>${f3(sc("entail_min"))}</td></tr>`
      + `<tr><td>Faithfulness</td><td>${f3(sc("faithfulness"))}</td></tr><tr><td>Outsider fit (lower = better)</td><td>${f3(sc("outsider_fit"))}</td></tr></table>`;
  }
  if (!here) h += `<button type="button" class="rb primary cmpgo" data-run="${r}" data-node="${i}">Open in ${esc(RUN_NAME[r])} &#8599;</button>`;
  return h + `</div>`;
}
async function fillCompare(i) {
  for (const r of RUN_IDS.filter(x => x !== RUN)) {
    const box = $("cmp-" + r); if (!box) continue;
    try {
      const O = await window.ROOTS_RUN(r); if (S.sel !== i || S.tab !== "cmp") return;
      const mt = matchIn(r, i);
      box.outerHTML = mt ? cmpCard(r, mt.i, mt, false, O) : `<div class="cmpcard" style="--rc:${RUN_COL[r]}"><div class="cmph"><i></i>${esc(RUN_NAME[r])}</div><div class="cmpm">No topic at this level in this run.</div></div>`;
    } catch (e) { box.innerHTML = `<div class="cmpm">Could not load this run (${esc(String(e))}).</div>`; }
  }
  if (S.sel === i && S.tab === "cmp" && !isPaper(i)) {
    const rows = [["avg_rating", "Mean rating", false], ["entail_min", "Entailment", false], ["faithfulness", "Faithfulness", false], ["outsider_fit", "Outsider fit", true]];
    const cols = await Promise.all(RUN_IDS.map(async r => { if (r === RUN) return {r, i, O: null}; const mt = matchIn(r, i); return {r, i: mt ? mt.i : -1, O: await window.ROOTS_RUN(r)}; }));
    const get = (c, k) => c.i < 0 ? null : c.O ? (c.O.sc[k] ? c.O.sc[k][c.i] : null) : valOf(c.i, k);
    const tb = `<div class="sec n">Side by side (best value in green)</div><table class="cmpall"><tr><th></th>${cols.map(c => `<th style="color:${RUN_COL[c.r]}">${esc(RUN_NAME[c.r])}</th>`).join("")}</tr>`
      + rows.map(([k, n, lo]) => cmpRow(k, n, cols.map(c => get(c, k)), lo)).join("") + `</table>`;
    $("pb").insertAdjacentHTML("beforeend", tb);
  }
}
$("pb").addEventListener("click", e => { const b = e.target.closest(".cmpgo"); if (!b) return; e.stopPropagation(); goRun(b.dataset.run, +b.dataset.node); }, true);
function goRun(r, node) {
  try { localStorage.setItem("roots-run", r); } catch (e) {}
  const u = location.pathname + "?run=" + encodeURIComponent(r) + (node >= 0 ? "#node=" + node : "");
  document.getElementById("loading") || document.body.insertAdjacentHTML("afterbegin", `<div id="loading"><div><div class="sp"></div>Opening ${esc(RUN_NAME[r])} ...</div></div>`);
  location.href = u;
}
const RUN_SHORT = {"baseline": "Baseline", "w_sem_0.5": "w_sem 0.5", "level_aware": "Level-aware"};
const rs = $("runSel"); rs.innerHTML = RUN_IDS.map(r => `<option value="${r}" title="${esc(RUN_NAME[r])}">${esc(RUN_SHORT[r])}</option>`).join("") + `<option value="all" title="All three runs side by side">All runs</option>`; rs.value = RUN;
$("runDot").style.background = RUN_COL[RUN];
rs.onchange = () => { const r = rs.value; if (r === "all") { try { localStorage.setItem("roots-run", RUN); } catch (e) {} location.href = location.pathname + "?run=all&from=" + RUN + (S.sel >= 0 ? "#node=" + S.sel : ""); return; } let node = -1; if (S.sel >= 0) { const mt = matchIn(r, S.sel); node = mt ? mt.i : -1; } goRun(r, node); };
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
/* ---------------- All runs mode ---------------- */
html:not(.allmode) #allview{display:none}
html.allmode main{display:none}
html.allmode header .search,html.allmode .tools>*:not(#themeBtn){display:none!important}
#allview{min-height:0;overflow:auto;padding:12px 14px 22px;display:flex;flex-direction:column;gap:12px;-webkit-overflow-scrolling:touch}
#allview>*{flex:none}
html.allmode .tools{overflow:visible}
.avbar{display:flex;flex-wrap:wrap;align-items:center;gap:10px}
.avbar .field select{max-width:240px}
.avs{flex:1 1 260px;max-width:460px;margin:0}
#avhits{position:absolute;top:44px;left:0;width:100%;min-width:280px;background:var(--panel);border:1px solid var(--line);border-radius:12px;box-shadow:var(--shadow);max-height:min(420px,60vh);overflow:auto;display:none;padding:6px;z-index:40}
.avhint{font-size:12px;color:var(--muted);flex:1 1 280px}
.avtabs{display:none;gap:6px;overflow-x:auto;scrollbar-width:none}
.avtabs button{flex:1 0 auto;display:flex;align-items:center;gap:7px;justify-content:center;border:1.5px solid var(--line2);background:var(--panel);border-radius:10px;padding:8px 10px;font-weight:700;font-size:12.5px;cursor:pointer;color:var(--muted)}
.avtabs button i{width:10px;height:10px;border-radius:50%;background:var(--rc)}
.avtabs button.on{border-color:var(--rc);color:var(--text);box-shadow:inset 0 -3px 0 var(--rc)}
.avgrid{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:12px}
.avp{border:1px solid var(--line);border-top:5px solid var(--rc);border-radius:14px;background:var(--stage);display:flex;flex-direction:column;min-width:0;overflow:hidden;box-shadow:var(--shadow-s)}
.avph{display:flex;align-items:center;gap:8px;padding:8px 10px;border-bottom:1px solid var(--line);background:var(--panel);min-width:0}
.avph i{width:11px;height:11px;border-radius:50%;background:var(--rc);flex:none}
.avph b{font-size:13px;white-space:nowrap}
.avst{font-size:10.5px;color:var(--muted);white-space:nowrap;overflow:hidden;text-overflow:ellipsis;min-width:0;flex:1}
.avz{display:flex;gap:4px;flex:none}
.avz button{width:28px;height:28px;border-radius:8px;border:1px solid var(--line);background:var(--soft);cursor:pointer;font-weight:800;color:var(--muted);font-size:14px;line-height:1}
.avz button:hover{color:var(--accent);border-color:var(--accent)}
.avc{position:relative;height:clamp(300px,52vh,620px);touch-action:none}
.avc canvas{display:block;cursor:grab;touch-action:none}
.avleg{position:absolute;left:8px;bottom:6px;font-size:11px;color:var(--muted);background:var(--halo);padding:2px 8px;border-radius:8px;display:flex;align-items:center;gap:5px}
.avleg i{width:10px;height:10px;border-radius:50%;display:inline-block;border:1px solid rgba(0,0,0,.3)}
.avinfo{min-width:0}
.avempty{border:1.5px dashed var(--line2);border-radius:14px;padding:18px;text-align:center;color:var(--muted);font-size:13.5px}
.avcards{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:12px;margin-bottom:12px}
.avcards .cmpcard{display:flex;flex-direction:column}
.cmpgo2{margin-top:auto;align-self:flex-start;text-decoration:none}
.avtbl{max-height:none}
.avnote{font-size:12px;color:var(--muted);margin-top:8px}
#avtip{position:fixed;z-index:300;pointer-events:none;max-width:300px;background:#0f172a;color:#fff;font-size:12px;line-height:1.45;padding:7px 10px;border-radius:9px;opacity:0;transition:opacity .12s;box-shadow:var(--shadow)}
@media (max-width:1100px){ .avcards{grid-template-columns:minmax(0,1fr)} }
@media (max-width:860px),(orientation:portrait) and (max-width:1024px){
  .avtabs{display:flex}
  .avgrid{grid-template-columns:minmax(0,1fr)}
  .avp{display:none} .avp.on{display:flex}
  .avc{height:clamp(280px,48vh,560px)}
  .avhint{display:none}
  #allview{padding:10px 10px 20px}
  html.allmode header{grid-template-columns:auto minmax(0,1fr) auto}
  html.allmode .tools{grid-column:3!important;grid-row:1;justify-self:end}
  html.allmode .runsel{grid-column:2}
}
'''
rep("</style>\n</head>", CSS + "</style>\n</head>")

# ------------------------------------------------------------------ dashboards (plain script after START)
DASH_JS = open(os.path.join(ROOT, "experiments", "comparison", "new_viewer_dashboards.js")).read()
ALL_JS = open(os.path.join(ROOT, "experiments", "comparison", "new_viewer_allmode.js")).read()
rep("</body>\n</html>", "<script>\n" + DASH_JS + "\n</script>\n<script>\n" + ALL_JS + "\n</script>\n</body>\n</html>")

open(OUT, "w").write(t)
print("wrote", OUT, len(t))
