/* ROOTS new viewer: the Experiments and Conference dashboards.
   Every number comes from window.EXTRA, which build_new_viewer.py fills from the repository files. */
(function () {
  "use strict";
  const $ = id => document.getElementById(id);
  const esc = s => String(s == null ? "" : s).replace(/[&<>"']/g, c => ({"&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;"}[c]));
  const RUNS = ["baseline", "w_sem_0.5", "level_aware"];
  const COL = {"baseline": "#1f5fbf", "w_sem_0.5": "#e89a1c", "level_aware": "#0f6b38"};
  const NAME = {"baseline": "Baseline (w_sem 0.75)", "w_sem_0.5": "w_sem 0.5", "level_aware": "Level-aware prompt"};
  const RED = "#c62828", GREEN = "#2e7d32", BLUE = "#1f5fbf", ORANGE = "#e89a1c", PURPLE = "#6a3d9a", BROWN = "#8d5524";
  const num = v => typeof v === "number" && isFinite(v);
  const pf = p => p <= 1e-300 ? "&lt; 1e-300" : (p < 1e-4 ? p.toExponential(1) : p.toFixed(4));
  const fx = (v, d = 3) => num(v) ? (Math.abs(v) < 1e-3 && v !== 0 ? v.toExponential(2) : v.toFixed(d)) : esc(v == null ? "n/a" : v);
  const sg = (v, d = 3) => (v > 0 ? "+" : "") + v.toFixed(d);
  const EX = () => window.EXTRA || {};

  /* ---------------- tooltip ---------------- */
  const tip = $("dtip");
  function showTip(html, e) { tip.innerHTML = html; tip.style.opacity = 1; const x = Math.min(e.clientX + 14, innerWidth - tip.offsetWidth - 8), y = Math.min(e.clientY + 12, innerHeight - tip.offsetHeight - 8); tip.style.left = x + "px"; tip.style.top = y + "px"; }
  function hideTip() { tip.style.opacity = 0; }
  document.addEventListener("mousemove", e => { const t = e.target.closest && e.target.closest("[data-tip]"); if (t && t.closest("#dash")) showTip(t.getAttribute("data-tip"), e); else hideTip(); });
  document.addEventListener("touchstart", e => { const t = e.target.closest && e.target.closest("[data-tip]"); if (t && t.closest("#dash")) { const p = e.touches[0]; showTip(t.getAttribute("data-tip"), {clientX: p.clientX, clientY: p.clientY}); setTimeout(hideTip, 2500); } }, {passive: true});

  /* ---------------- chart helpers (SVG) ---------------- */
  function nice(lo, hi, pad = 0.08) { const s = (hi - lo) || Math.abs(hi) || 1; return [lo - pad * s, hi + pad * s]; }
  function axis(x0, x1, y0, y1, ylo, yhi, ticks, xlabels, xl, yl, yfmt) {
    let s = "";
    for (let k = 0; k <= ticks; k++) { const v = ylo + (yhi - ylo) * k / ticks, y = y1 - (v - ylo) / (yhi - ylo) * (y1 - y0);
      s += `<line x1="${x0}" x2="${x1}" y1="${y}" y2="${y}" stroke="var(--line)" stroke-width="1"/><text x="${x0 - 7}" y="${y + 4}" font-size="11" text-anchor="end" fill="var(--muted)">${(yfmt || (v => v.toFixed(2)))(v)}</text>`; }
    s += `<rect x="${x0}" y="${y0}" width="${x1 - x0}" height="${y1 - y0}" fill="none" stroke="var(--text)" stroke-width="1.6"/>`;
    if (xl) s += `<text x="${(x0 + x1) / 2}" y="${y1 + 36}" font-size="12" font-weight="700" text-anchor="middle" fill="var(--text)">${esc(xl)}</text>`;
    if (yl) s += `<text transform="translate(${x0 - 46},${(y0 + y1) / 2}) rotate(-90)" font-size="12" font-weight="700" text-anchor="middle" fill="var(--text)">${esc(yl)}</text>`;
    return s;
  }
  function lineChart(o) {   // o: {series:[{name,color,pts:[[x,y,lo,hi]]}], xs, xl, yl, band, lowerBetter}
    const W = 620, H = 330, x0 = 66, x1 = W - 16, y0 = 14, y1 = H - 52;
    const all = []; o.series.forEach(s => s.pts.forEach(p => { all.push(p[1]); if (o.band && num(p[2])) { all.push(p[2], p[3]); } }));
    const [lo, hi] = nice(Math.min(...all), Math.max(...all));
    const xs = o.xs, X = x => x0 + (xs.indexOf(x) + 0.5) / xs.length * (x1 - x0), Y = v => y1 - (v - lo) / (hi - lo) * (y1 - y0);
    let s = axis(x0, x1, y0, y1, lo, hi, 5, null, o.xl, o.yl);
    xs.forEach(x => { s += `<text x="${X(x)}" y="${y1 + 17}" font-size="11" text-anchor="middle" fill="var(--muted)">${x}</text>`; });
    if (o.band) o.series.forEach(sr => { const p = sr.pts.filter(q => num(q[2])); if (p.length > 1) s += `<path d="M${p.map(q => X(q[0]) + "," + Y(q[3])).join("L")}L${p.slice().reverse().map(q => X(q[0]) + "," + Y(q[2])).join("L")}Z" fill="${sr.color}" opacity=".15"/>`; });
    o.series.forEach((sr, si) => { s += `<polyline fill="none" stroke="${sr.color}" stroke-width="2.6" points="${sr.pts.map(p => X(p[0]) + "," + Y(p[1])).join(" ")}"/>`;
      const shp = ["circle", "rect", "tri"][si % 3];
      sr.pts.forEach(p => { const cx = X(p[0]), cy = Y(p[1]), t = `data-tip="<b>${esc(sr.name)}</b><br>${esc(o.xl || "x")} ${p[0]}: <b>${p[1].toFixed(3)}</b>${num(p[2]) ? `<br>95% CI ${p[2].toFixed(3)} to ${p[3].toFixed(3)}` : ""}"`;
        if (shp === "circle") s += `<circle cx="${cx}" cy="${cy}" r="5.2" fill="${sr.color}" stroke="#000" stroke-width="1.3" ${t}/>`;
        else if (shp === "rect") s += `<rect x="${cx - 4.8}" y="${cy - 4.8}" width="9.6" height="9.6" fill="${sr.color}" stroke="#000" stroke-width="1.3" ${t}/>`;
        else s += `<path d="M${cx},${cy - 6.2}L${cx + 5.8},${cy + 4.4}L${cx - 5.8},${cy + 4.4}Z" fill="${sr.color}" stroke="#000" stroke-width="1.3" ${t}/>`; }); });
    return `<svg viewBox="0 0 ${W} ${H}" role="img" aria-label="${esc(o.yl || "chart")}">${s}</svg>` + legend(o.series);
  }
  function legend(series) { return `<div class="dleg">${series.map(s => `<span><i style="background:${s.color}"></i>${esc(s.name)}</span>`).join("")}</div>`; }
  function hbar(rows, o) {   // rows: [{name, v, color, tip}] horizontal bars, value labels
    const W = 620, rh = 26, x0 = o.left || 210, x1 = W - 70, H = rows.length * rh + 40, vals = rows.map(r => r.v);
    const lo = Math.min(0, ...vals), hi = Math.max(...vals) * 1.05 || 1, X = v => x0 + (v - lo) / (hi - lo) * (x1 - x0);
    let s = `<line x1="${X(0)}" x2="${X(0)}" y1="6" y2="${H - 28}" stroke="var(--text)" stroke-width="1.4"/>`;
    rows.forEach((r, k) => { const y = 10 + k * rh, xa = X(Math.min(0, r.v)), xb = X(Math.max(0, r.v));
      s += `<text x="${x0 - 8}" y="${y + 13}" font-size="11.5" text-anchor="end" fill="var(--text)">${esc(r.name)}</text>`;
      s += `<rect x="${xa}" y="${y}" width="${Math.max(1.5, xb - xa)}" height="${rh - 8}" rx="3" fill="${r.color}" stroke="#000" stroke-width="1.2" data-tip="${esc(r.tip || r.name + ": " + r.v.toFixed(3))}"/>`;
      s += `<text x="${xb + 6}" y="${y + 13}" font-size="11" font-weight="700" fill="var(--text)" font-family="JetBrains Mono, Consolas, monospace">${o.fmt ? o.fmt(r.v) : r.v.toFixed(3)}</text>`; });
    if (o.xl) s += `<text x="${(x0 + x1) / 2}" y="${H - 6}" font-size="12" font-weight="700" text-anchor="middle" fill="var(--text)">${esc(o.xl)}</text>`;
    return `<svg viewBox="0 0 ${W} ${H}" role="img" aria-label="${esc(o.xl || "bars")}">${s}</svg>`;
  }
  function forest(rows, o) {  // rows: [{name, v, lo, hi, color, tip}], reference line at o.ref
    const W = 620, rh = 26, x0 = o.left || 200, x1 = W - 76, H = rows.length * rh + 46;
    const vals = rows.flatMap(r => [r.lo, r.hi, o.ref]); let [lo, hi] = nice(Math.min(...vals), Math.max(...vals), 0.1);
    if (o.log) { lo = Math.log(Math.min(...vals) * 0.92); hi = Math.log(Math.max(...vals) * 1.08); }
    const T = v => o.log ? Math.log(v) : v, X = v => x0 + (T(v) - lo) / (hi - lo) * (x1 - x0);
    let s = `<line x1="${X(o.ref)}" x2="${X(o.ref)}" y1="4" y2="${H - 32}" stroke="var(--text)" stroke-width="1.4" stroke-dasharray="4 3"/>`;
    const tk = o.log ? [0.6, 0.8, 1, 1.25, 1.5, 1.75, 2].filter(v => Math.log(v) >= lo && Math.log(v) <= hi) : [0, 1, 2, 3, 4].map(k => lo + (hi - lo) * k / 4);
    tk.forEach(v => { s += `<text x="${X(v)}" y="${H - 18}" font-size="10.5" text-anchor="middle" fill="var(--muted)">${o.log ? v : v.toFixed(2)}</text>`; });
    rows.forEach((r, k) => { const y = 14 + k * rh;
      s += `<text x="${x0 - 8}" y="${y + 4}" font-size="11.5" text-anchor="end" fill="var(--text)">${esc(r.name)}</text>`;
      s += `<line x1="${X(r.lo)}" x2="${X(r.hi)}" y1="${y}" y2="${y}" stroke="#000" stroke-width="2"/>`;
      s += `<circle cx="${X(r.v)}" cy="${y}" r="6" fill="${r.color}" stroke="#000" stroke-width="1.4" data-tip="${esc(r.tip || "")}"/>`;
      s += `<text x="${x1 + 8}" y="${y + 4}" font-size="11" font-weight="700" fill="var(--text)" font-family="JetBrains Mono, Consolas, monospace">${o.fmt ? o.fmt(r.v) : r.v.toFixed(3)}</text>`; });
    if (o.xl) s += `<text x="${(x0 + x1) / 2}" y="${H - 2}" font-size="12" font-weight="700" text-anchor="middle" fill="var(--text)">${esc(o.xl)}</text>`;
    return `<svg viewBox="0 0 ${W} ${H}" role="img" aria-label="${esc(o.xl || "forest")}">${s}</svg>`;
  }
  function vbars(groups, o) {   // groups: [{label, vals:[{name,v,color,hatch}]}]
    const W = 620, H = 330, x0 = 60, x1 = W - 12, y0 = 18, y1 = H - 62;
    const all = groups.flatMap(g => g.vals.map(v => v.v)); const hi = Math.max(...all) * 1.22, lo = 0;
    const gw = (x1 - x0) / groups.length, n = groups[0].vals.length, bw = Math.min(46, gw * 0.78 / n);
    let s = axis(x0, x1, y0, y1, lo, hi, 4, null, null, o.yl, o.yfmt);
    groups.forEach((g, gi) => { const cx = x0 + gw * (gi + 0.5);
      g.vals.forEach((v, k) => { const x = cx + (k - n / 2) * bw, y = y1 - (v.v - lo) / (hi - lo) * (y1 - y0);
        s += `<rect x="${x}" y="${y}" width="${bw - 2}" height="${y1 - y}" fill="${v.color}" stroke="#000" stroke-width="1.3" data-tip="<b>${esc(v.name)}</b><br>${esc(g.label)}: <b>${(o.fmt || (z => z.toFixed(3)))(v.v)}</b>"/>`;
        const tx = x + (bw - 2) / 2, lab = (o.fmt || (z => z.toFixed(3)))(v.v);
        s += bw < 34 ? `<text transform="translate(${tx + 3.5},${y - 5}) rotate(-90)" font-size="10" font-weight="700" fill="var(--text)">${lab}</text>`
                     : `<text x="${tx}" y="${y - 5}" font-size="10" font-weight="700" text-anchor="middle" fill="var(--text)">${lab}</text>`; });
      s += `<text x="${cx}" y="${y1 + 17}" font-size="11.5" font-weight="650" text-anchor="middle" fill="var(--text)">${esc(g.label)}</text>`; });
    return `<svg viewBox="0 0 ${W} ${H}" role="img" aria-label="${esc(o.yl || "bars")}">${s}</svg>` + (o.legend ? legend(o.legend) : "");
  }
  const card = (title, sub, body) => `<div class="dcard"><h4>${title}</h4>${sub ? `<div class="sub">${sub}</div>` : ""}${body}</div>`;
  const kpi = (k, v, s, c) => `<div class="kpi" style="--kc:${c || "var(--accent)"}"><div class="k">${k}</div><div class="v">${v}</div><div class="s">${s}</div></div>`;

  /* ================= EXPERIMENTS ================= */
  const H = () => EX().headline || [];
  const row = m => H().find(r => r.metric === m) || {};
  const test = (metric, lv) => (EX().tests || []).find(t => t.metric === metric && String(t.levels).startsWith(lv)) || {};
  const nav = r => (EX().tests || []).find(t => t.metric === "LLM navigation step accuracy" && t.levels === r) || {};
  const EXP = {
    overview() {
      const f = test("faithfulness", "levels 3"), o = test("outsider_fit", "levels 3"), g = test("specificity_gap", "levels 3"), e = test("entail_min", "levels 3");
      const nl = nav("level_aware"), nw = nav("w_sem_0.5");
      let h = `<p class="dlead">Three runs of ROOTS over the same <b>40,768</b> ICLR 2027 papers, same models, same seed. Each experiment changes <b>one thing</b>. All description and navigation numbers are taken <b>before</b> the 72B rewrite (stage s14) for every run, so the comparison is fair.</p>`;
      h += `<div class="runcards">` + (EX().runs || []).map(r => `<div class="runcard" style="--rc:${r.color}"><h4><i></i>${esc(r.name)}</h4><p>${esc(r.what)}</p><p>Tree MD5 <span class="tsrc">${esc(r.md5.slice(0, 12))}...</span></p><span class="st">${esc(r.status)}</span></div>`).join("") + `</div>`;
      h += `<div class="kpis">`
        + kpi("Level-aware: faithfulness", sg(f.difference), `levels 3-13, paired over ${(f.n_nodes || 0).toLocaleString()} topics, 95% CI ${f.ci95_lo.toFixed(3)} to ${f.ci95_hi.toFixed(3)}`, COL.level_aware)
        + kpi("Level-aware: entailment", sg(e.difference), `95% CI ${e.ci95_lo.toFixed(3)} to ${e.ci95_hi.toFixed(3)}`, COL.level_aware)
        + kpi("Level-aware: outsider fit", sg(o.difference), `also fits nearby non-members more (lower is better); CI ${o.ci95_lo.toFixed(3)} to ${o.ci95_hi.toFixed(3)}`, RED)
        + kpi("Level-aware: specificity gap", sg(g.difference, 4), `no change: CI ${g.ci95_lo.toFixed(3)} to ${g.ci95_hi.toFixed(3)}`, PURPLE)
        + kpi("Level-aware: navigation", sg(100 * nl.difference, 1) + " pts", `${(100 * nl.mean_baseline).toFixed(1)}% to ${(100 * nl.mean_run).toFixed(1)}%, p = ${nl.p_value.toFixed(3)}`, RED)
        + kpi("w_sem 0.5: navigation", sg(100 * nw.difference, 1) + " pts", `${(100 * nw.mean_baseline).toFixed(1)}% to ${(100 * nw.mean_run).toFixed(1)}%, p = ${nw.p_value.toFixed(2)}`, COL["w_sem_0.5"])
        + `</div>`;
      h += `<div class="verdict"><h4>What we learned</h4>`
        + `<p><b style="color:${COL["w_sem_0.5"]}">w_sem 0.5</b> builds a different tree (a level-1 pair keeps on average only <b>${(EX().overlap[0].jaccard * 100).toFixed(0)}%</b> Jaccard overlap with the baseline's best match), yet every quality number stays almost the same. The tree is robust to this weight, so 0.75 is a fine default.</p>`
        + `<p><b style="color:${COL.level_aware}">Level-aware</b> makes upper-level descriptions clearly easier to entail and more faithful, but they fit nearby outside papers by the same amount more, the specificity gap does not move, and an LLM finds the right branch less often. The text becomes <b>more general, not more precise</b>.</p>`
        + `<p>At levels 1-2, where the level-aware prompt does not change, every paired difference is exactly <b>0.000</b>, which confirms the test.</p></div>`;
      h += `<div class="dgrid">` + card("Key numbers, three runs", "Stage s05 and s08 values, levels 1-13, node weighted. Hover a bar for the value.", vbars([
        ["Faithfulness", "Faithfulness - node weighted (L1-13)"], ["Entailment", "Entailment (min of children) - node weighted (L1-13)"], ["Outsider fit (lower = better)", "Outsider fit (fits a nearby non-member) - node weighted (L1-13)"],
        ["Navigation", "LLM navigation step accuracy"], ["Critic P@3", "Critic precision@3, LLM with tree"]].map(([l, m]) => ({label: l, vals: RUNS.map(r => ({name: NAME[r], v: row(m)[r], color: COL[r]}))})),
        {yl: "Score", legend: RUNS.map(r => ({name: NAME[r], color: COL[r]}))}))
        + card("Faithfulness by tree level", "Shaded band = 95% bootstrap CI. Level-aware stays high at the top of the tree.", perLevel("faithfulness", "Faithfulness", true)) + `</div>`;
      return h;
    },
    metrics() {
      let h = `<p class="dlead">Every comparison number (<b>${H().length}</b> rows), straight from <span class="tsrc">experiments/comparison/headline_comparison.csv</span>. Green = best in the row (by the "better" column). Type to filter.</p><div class="fbox"><input id="mf" placeholder="Filter metrics, e.g. faithfulness, navigation, tree ..."></div>`;
      h += `<div class="tblwrap"><table class="dt" id="mtab"><tr><th>Metric</th><th>Better</th>${RUNS.map(r => `<th style="color:${COL[r]}">${esc(NAME[r])}</th>`).join("")}<th>Source / note</th></tr>`;
      let last = "";
      H().forEach(m => {
        if (m.stage !== last) { h += `<tr class="grp"><td colspan="6">${esc(m.stage)}</td></tr>`; last = m.stage; }
        const inv = /INVALID/.test(m.note || ""), vals = RUNS.map(r => (inv && r === "level_aware") ? null : (num(m[r]) ? m[r] : null)), ok = vals.filter(v => v !== null);
        let best = null; if ((m.better === "higher" || m.better === "lower") && ok.length > 1 && Math.max(...ok) !== Math.min(...ok)) best = m.better === "higher" ? Math.max(...ok) : Math.min(...ok);
        h += `<tr data-f="${esc((m.metric + " " + m.stage + " " + (m.note || "")).toLowerCase())}"><td>${esc(m.metric)}</td><td><span class="pill2">${esc(m.better)}</span></td>`
          + RUNS.map((r, k) => `<td class="n${vals[k] !== null && vals[k] === best ? " best" : ""}${inv && r === "level_aware" ? " bad" : ""}">${inv && r === "level_aware" ? "invalid" : (typeof m[r] === "string" && m[r].length > 14 ? esc(m[r].slice(0, 10)) + "..." : fx(m[r], 4))}</td>`).join("")
          + `<td><span class="tsrc">${esc(m.source)}</span>${m.note ? `<br>${esc(m.note)}` : ""}</td></tr>`;
      });
      return h + `</table></div>`;
    },
    levels() {
      return `<p class="dlead">Each point is one tree level (1 = pairs of papers, 13 = five broad areas). Levels 14-16 hold 1-3 topics and are left out. Hover a point for its value.</p><div class="dgrid">`
        + card("Faithfulness", "Does the description fit its member papers? Higher is better.", perLevel("faithfulness", "Faithfulness", true))
        + card("Entailment by both children", "Do both child topics support the parent text? Higher is better.", perLevel("entail_min", "Entailment"))
        + card("Outsider fit", "Does the text also fit a nearby non-member? Lower is more specific.", perLevel("outsider_fit", "Outsider fit"))
        + card("Specificity gap", "Members minus nearest outsider. Higher is better.", perLevel("specificity_gap", "Specificity gap"))
        + card("Words per description", "At writing time (stage s04). Level-aware writes shorter text near the top.", perLevelWords())
        + card("LLM navigation by depth", "Share of steps where an LLM picks the right child from the two descriptions (stage s08).", navDepth()) + `</div>`;
    },
    tests() {
      const ts = (EX().tests || []).filter(t => String(t.levels).startsWith("levels 3"));
      const lab = {faithfulness: "Faithfulness", entail_min: "Entailment", outsider_fit: "Outsider fit (lower = better)", specificity_gap: "Specificity gap", informativeness: "Informativeness"};
      let h = `<p class="dlead">Baseline and level-aware share the exact same tree, so each topic is compared with itself (paired bootstrap, 2,000 resamples). Dots are mean differences (level-aware minus baseline) with 95% CI.</p><div class="dgrid">`;
      h += card("Level-aware minus baseline, levels 3-13", `${(ts[0] || {}).n_nodes || 0} topics. A CI that crosses the dashed zero line means no real change.`,
        forest(ts.map(t => ({name: lab[t.metric] || t.metric, v: t.difference, lo: t.ci95_lo, hi: t.ci95_hi, color: t.metric === "outsider_fit" ? RED : (t.ci95_lo > 0 ? COL.level_aware : PURPLE),
          tip: `<b>${esc(lab[t.metric])}</b><br>baseline ${t.mean_baseline.toFixed(3)} &rarr; level-aware ${t.mean_run.toFixed(3)}<br>difference <b>${sg(t.difference)}</b> [${t.ci95_lo.toFixed(3)}, ${t.ci95_hi.toFixed(3)}]`})), {ref: 0, xl: "Difference (level-aware minus baseline)", fmt: v => sg(v)}));
      const nv = (EX().tests || []).filter(t => t.metric === "LLM navigation step accuracy");
      h += card("Navigation accuracy: two-proportion z test", "Run minus baseline, stage s08 items (before s14).",
        `<div class="tblwrap" style="max-height:none"><table class="dt" style="min-width:0"><tr><th>Run</th><th>Baseline</th><th>Run</th><th>Diff</th><th>z</th><th>p</th></tr>`
        + nv.map(t => `<tr><td style="color:${COL[t.levels]};font-weight:700">${esc(NAME[t.levels])}</td><td class="n">${(100 * t.mean_baseline).toFixed(1)}%</td><td class="n">${(100 * t.mean_run).toFixed(1)}%</td><td class="n ${t.p_value < 0.05 ? "bad" : ""}">${sg(100 * t.difference, 1)} pts</td><td class="n">${t.z.toFixed(2)}</td><td class="n">${t.p_value.toFixed(3)}</td></tr>`).join("") + `</table></div>`
        + `<div class="note ${nv.some(t => t.p_value < 0.05) ? "bad" : "good"}">w_sem 0.5: no difference (p = ${nv[0] ? nv[0].p_value.toFixed(2) : "?"}). Level-aware: navigation drops, and the drop is significant at the 5% level.</div>`);
      const z = (EX().tests || []).filter(t => String(t.levels).startsWith("levels 1-2"));
      h += card("Control check: levels 1-2", "The level-aware prompt does not change levels 1-2, so every difference there must be zero.",
        `<div class="tblwrap" style="max-height:none"><table class="dt" style="min-width:0"><tr><th>Metric</th><th>Topics</th><th>Difference</th></tr>` + z.map(t => `<tr><td>${esc(lab[t.metric] || t.metric)}</td><td class="n">${t.n_nodes.toLocaleString()}</td><td class="n">${sg(t.difference)}</td></tr>`).join("") + `</table></div>`);
      return h + `</div>`;
    },
    overlap() {
      const ov = EX().overlap || [];
      return `<p class="dlead">How different is the w_sem 0.5 tree? For every baseline topic we find the w_sem 0.5 topic at the same level that shares the most papers and measure the overlap (Jaccard: 1 = exactly the same papers). The compare tab in the side panel uses the same matching.</p><div class="dgrid">`
        + card("Mean overlap with the best matching topic", "Baseline vs w_sem 0.5, by level.", vbars(ov.filter(o => o.level <= 16).map(o => ({label: String(o.level), vals: [{name: "Jaccard overlap", v: o.jaccard, color: ORANGE}]})), {yl: "Mean Jaccard", fmt: v => v.toFixed(2)}))
        + card("Tree structure, baseline vs w_sem 0.5", "Same metrics as the baseline report. Level-aware uses the baseline tree.", vbars([["Dasgupta (lower better)", "Dasgupta cost (normalised)"], ["Dendrogram purity", "Dendrogram purity vs primary area"], ["K-free area", "K-free area agreement (micro)"], ["K-free keyword", "K-free keyword agreement (micro)"]]
          .map(([l, m]) => ({label: l, vals: ["baseline", "w_sem_0.5"].map(r => ({name: NAME[r], v: row(m)[r], color: COL[r]}))})), {yl: "Score", legend: ["baseline", "w_sem_0.5"].map(r => ({name: NAME[r], color: COL[r]}))}))
        + `</div><div class="note">Pairs at level 1 overlap the most (<b>${ov[0] ? ov[0].jaccard.toFixed(2) : "?"}</b>); in the middle of the tree the overlap is lowest (about <b>${Math.min(...ov.filter(o => o.level >= 3 && o.level <= 13).map(o => o.jaccard)).toFixed(2)}</b>), so the two trees group papers quite differently, even though their quality numbers are almost equal.</div>`;
    },
    notes() {
      return `<p class="dlead">How the comparison was made fair, and what is still pending.</p>`
        + `<div class="note"><b>Same stage for every run.</b> Stage s14 (72B rewrite of the top topics) finished for the baseline and w_sem 0.5, but stopped part way in the level-aware run (GPU out of memory after rewriting 227 topics). So description numbers come from stages s04/s05 and navigation from s08 for all three runs. The topic texts you see in the tree are each run's final texts.</div>`
        + `<div class="note bad"><b>Intrusion test of the level-aware run is invalid.</b> Its first pass in stage s08 cuts the answer in every run (about 98% empty answers); stage s14 re-scores it from answer probabilities. The baseline (0.794) and w_sem 0.5 (0.805) use the s14 numbers; level-aware waits for its s14 re-run.</div>`
        + `<div class="note"><b>Levels 14-16</b> hold only 1-3 topics, so they are left out of averages and charts.</div>`
        + `<div class="note good"><b>Checks that passed.</b> Level-aware and baseline trees have the same MD5; w_sem 0.5 has a new one. The w_sem 0.5 structure metrics equal the baseline's own "keyword-heavy" stability tree. In the level-aware run, 4 of 30,576 texts changed at levels 1-2 and 97.5-100% changed at levels 3 and above, exactly as designed.</div>`
        + `<div class="note"><b>Still to do on the GPU:</b> level-aware s14 + s16 (about 1 hour), the leaf-aware experiment (5-6 hours), and the December 16 update after decisions.</div>`;
    }
  };
  function perLevel(col, yl, band) {
    const pl = EX().perlevel || [];
    return lineChart({xs: Array.from({length: 13}, (_, k) => k + 1), xl: "Tree level", yl, band,
      series: RUNS.map(r => ({name: NAME[r], color: COL[r], pts: pl.filter(p => p.run === r && p.level <= 13 && num(p[col])).map(p => [p.level, p[col], band ? p[col + "_ci_lo"] : null, band ? p[col + "_ci_hi"] : null])}))});
  }
  function perLevelWords() {
    const w = EX().words || [];
    return lineChart({xs: Array.from({length: 13}, (_, k) => k + 1), xl: "Tree level", yl: "Words", series: RUNS.map(r => ({name: NAME[r], color: COL[r], pts: w.filter(p => p.level <= 13).map(p => [p.level, p[r]])}))});
  }
  function navDepth() {
    const nd = EX().navdepth || {}; const xs = Object.keys(nd.baseline || {}).map(Number).sort((a, b) => a - b);
    return lineChart({xs, xl: "Depth from the root", yl: "Right child chosen", series: RUNS.map(r => ({name: NAME[r], color: COL[r], pts: xs.filter(x => nd[r] && nd[r][x] != null).map(x => [x, nd[r][x]])}))});
  }

  /* area table: one row per research area, dot + 95% CI against a dashed reference line; area names open the topic on the tree */
  function areaTable(rows, o) {
    const vals = rows.flatMap(r => [r.lo, r.hi]).concat([o.ref]); const [lo, hi] = nice(Math.min(...vals), Math.max(...vals), 0.06);
    const P = v => (100 * (v - lo) / (hi - lo)).toFixed(2) + "%";
    return `<div class="tblwrap" style="max-height:none"><table class="dt atab"><tr><th>${esc(o.area || "Research area")}</th><th>Papers</th><th>${esc(o.vname)}</th><th>vs ICLR</th><th>95% CI (dashed = all ICLR ${esc(o.fmt(o.ref))})</th></tr>`
      + rows.map(r => { const d = r.v - o.ref, sig = r.lo > o.ref || r.hi < o.ref;
        return `<tr data-tip="<b>${esc(r.label)}</b><br>${esc(o.vname)}: <b>${o.fmt(r.v)}</b><br>95% CI ${o.fmt(r.lo)} to ${o.fmt(r.hi)}<br>${r.size.toLocaleString()} papers${sig ? "<br>differs from all ICLR" : "<br>not different from all ICLR"}">`
          + `<td class="l" data-node="${r.node}" title="Open on the tree">${esc(r.label)}</td><td class="n">${r.size.toLocaleString()}</td><td class="n"><b>${o.fmt(r.v)}</b></td>`
          + `<td class="n"><span class="dif ${sig ? (d > 0 ? "up" : "dn") : ""}">${o.dfmt(d)}</span></td>`
          + `<td class="bc"><div class="ab"><u class="ref" style="left:${P(o.ref)}"></u><i class="ci" style="left:${P(r.lo)};width:calc(${P(r.hi)} - ${P(r.lo)})"></i><b class="pt" style="left:${P(r.v)};background:${sig ? (d > 0 ? o.hiCol : o.loCol) : PURPLE}"></b></div></td></tr>`; }).join("")
      + `</table></div>`;
  }
  /* dumbbell: two groups per row (o.cols), rows already sorted */
  function dumbbell(rows, o) {
    const W = 620, rh = 24, x0 = o.left || 160, x1 = W - 92, H = rows.length * rh + 52;
    const mx = Math.max(...rows.flatMap(r => [r.a, r.w])) * 1.06, st = [0.01, 0.02, 0.05, 0.1, 0.2, 0.25, 0.5, 1].find(v => mx / v <= 5) || 1, nt = Math.ceil(mx / st), hi = nt * st, X = v => x0 + v / hi * (x1 - x0);
    let s = "";
    for (let k = 0; k <= nt; k++) { const v = st * k, x = X(v);
      s += `<line x1="${x}" x2="${x}" y1="6" y2="${H - 40}" stroke="var(--line)"/><text x="${x}" y="${H - 26}" font-size="10.5" text-anchor="middle" fill="var(--muted)">${o.fmt(v)}</text>`; }
    rows.forEach((r, k) => { const y = 16 + k * rh, d = r.w - r.a;
      s += `<text x="${x0 - 8}" y="${y + 4}" font-size="11.5" text-anchor="end" fill="${r.type === "strength" ? GREEN : "var(--text)"}" font-weight="${r.type === "strength" ? 700 : 400}">${esc(r.name)}</text>`;
      s += `<line x1="${X(r.a)}" x2="${X(r.w)}" y1="${y}" y2="${y}" stroke="#000" stroke-width="2"/>`;
      const tip = `data-tip="<b>${esc(r.name)}</b><br>${esc(o.names[1])}: <b>${o.fmt(r.w)}</b><br>${esc(o.names[0])}: <b>${o.fmt(r.a)}</b><br>difference ${(d >= 0 ? "+" : "") + (o.dfmt || o.fmt)(d)}<br>FDR q = ${pf(r.q)}"`;
      s += `<circle cx="${X(r.a)}" cy="${y}" r="6" fill="${o.cols[0]}" stroke="#000" stroke-width="1.4" ${tip}/>`;
      s += `<rect x="${X(r.w) - 5.5}" y="${y - 5.5}" width="11" height="11" fill="${o.cols[1]}" stroke="#000" stroke-width="1.4" ${tip}/>`;
      s += `<text x="${x1 + 10}" y="${y + 4}" font-size="11" font-weight="700" fill="${r.q < 0.05 ? (d > 0 ? o.cols[1] : o.cols[0]) : "var(--muted)"}" font-family="JetBrains Mono, Consolas, monospace">${(d >= 0 ? "+" : "") + (o.dfmt || o.fmt)(d)}${r.q < 0.05 ? " &#9679;" : ""}</text>`; });
    s += `<text x="${(x0 + x1) / 2}" y="${H - 6}" font-size="12" font-weight="700" text-anchor="middle" fill="var(--text)">${esc(o.xl)}</text>`;
    return `<svg viewBox="0 0 ${W} ${H}" role="img" aria-label="${esc(o.xl)}">${s}</svg>`
      + `<div class="dleg"><span><i style="background:${o.cols[0]};border-radius:50%"></i>${esc(o.names[0])}</span><span><i style="background:${o.cols[1]}"></i>${esc(o.names[1])}</span><span>&#9679; = significant after FDR (q &lt; 0.05)</span><span style="color:${GREEN};font-weight:700">green names = praise</span></div>`;
  }

  /* ================= CONFERENCE ================= */
  const C = () => EX().conf || {};
  const CONF = {
    overview() {
      const d = C().data || {}, k = C().key || {};
      let h = `<p class="dlead">The whole of ICLR 2027 as seen by ROOTS (baseline run). Review snapshot: <b>${esc(d.snapshot || "")}</b>. Every number is from <span class="tsrc">results/results.json</span> and <span class="tsrc">results/tables/</span>.</p><div class="kpis">`
        + kpi("Papers", (d.n_papers || 0).toLocaleString(), `${(d.n_active || 0).toLocaleString()} active, ${(d.n_withdrawn || 0).toLocaleString()} withdrawn`, BLUE)
        + kpi("Reviews", (d.n_reviews || 0).toLocaleString(), `${(d.mean_reviews_per_paper || 0).toFixed(2)} per paper`, GREEN)
        + kpi("Discussion comments", (d.n_comments || 0).toLocaleString(), `${(d.papers_with_author_response || 0).toLocaleString()} papers with an author response`, ORANGE)
        + kpi("Tree", "16 levels", `${(d.n_papers - 1 || 0).toLocaleString()} described topics`, PURPLE)
        + kpi("Tag agreement", fx(k.kappa, 3), "mean Cohen's kappa, Qwen-14B vs Qwen-32B", BROWN)
        + kpi("Tags explain", (100 * (k.r2 || 0)).toFixed(1) + "%", "of review-rating variance", RED)
        + kpi("Level-1 faithfulness", (100 * (k.faith1 || 0)).toFixed(1) + "%", "descriptions that fit their papers", GREEN)
        + kpi("Navigation", (100 * (k.nav || 0)).toFixed(1) + "%", "LLM picks the right branch (chance 50%)", BLUE)
        + `</div><div class="dgrid">`;
      const pv = C().prevalence || [];
      h += card("How often each criticism and praise appears", "Share of all 126,315 reviews. Red = weakness, green = strength.", hbar(pv.map(p => ({name: p.name, v: p.v, color: p.type === "weakness" ? RED : GREEN, tip: `<b>${esc(p.name)}</b><br>${(100 * p.v).toFixed(1)}% of reviews<br>kappa q14 vs q32: ${fx(p.kappa)}`})), {fmt: v => (100 * v).toFixed(1) + "%", xl: "Share of reviews", left: 150}));
      const st = C().stages || [];
      h += card("Run time of every stage (baseline)", `Total <b>${st.reduce((a, s) => a + s.minutes, 0).toFixed(1)} minutes</b> (about ${(st.reduce((a, s) => a + s.minutes, 0) / 60).toFixed(1)} hours) of compute on 4 A100 GPUs; queue time not included.`,
        hbar(st.map(s => ({name: s.stage, v: s.minutes, color: s.minutes > 40 ? ORANGE : BLUE, tip: `<b>${esc(s.stage)}</b><br>${s.minutes} minutes`})), {fmt: v => v.toFixed(1) + " min", xl: "Minutes", left: 110}));
      return h + `</div>`;
    },
    rating() {
      const cf = C().coef || [];
      let h = `<p class="dlead">A regression of each review's rating on its tags (with area fixed effects, ${(C().key || {}).n_reviews ? (C().key.n_reviews).toLocaleString() : ""} reviews). Each dot is the change in rating when a review raises that point; lines are 95% CIs.</p><div class="dgrid">`;
      h += card("Which criticism costs points, which praise earns them", `R&sup2; = <b>${fx((C().key || {}).r2)}</b>. Red = weakness, green = praise.`,
        forest(cf.map(c => ({name: c.name, v: c.coef, lo: c.ci_lo, hi: c.ci_hi, color: c.coef < 0 ? RED : GREEN, tip: `<b>${esc(c.name)}</b><br>${sg(c.coef)} rating points<br>95% CI ${c.ci_lo.toFixed(3)} to ${c.ci_hi.toFixed(3)}<br>p = ${c.p.toExponential(1)}`})), {ref: 0, xl: "Change in review rating", fmt: v => sg(v), left: 160}));
      const eta = C().eta2 || [], meth = [["tree", "ROOTS tree", BLUE], ["kmeans", "k-means", ORANGE], ["balanced_kmeans", "balanced k-means", GREEN], ["ward", "Ward", PURPLE], ["recursive_2means", "recursive 2-means", BROWN]];
      const Ks = [...new Set(eta.filter(e => e.method === "tree").map(e => e.K))].sort((a, b) => a - b).filter(K => K >= 5 && K <= 2548);
      h += card("Does the grouping explain ratings beyond chance?", "Excess eta&sup2; (above a random grouping of the same sizes) for mean rating, by number of groups K. Higher = topics differ more in rating.",
        lineChart({xs: Ks, xl: "Number of groups K", yl: "Excess eta squared", series: meth.map(([m, n, c]) => ({name: n, color: c, pts: Ks.map(K => { const e = eta.find(x => x.method === m && x.K === K); return e ? [K, e.excess] : null; }).filter(Boolean)})).filter(s => s.pts.length)}));
      return h + `</div><div class="note">The rating signal of the tree is significant at <b>all 15</b> levels tested (permutation p = 0.001, the smallest possible with 1,000 permutations). A mixed model at level 7 gives an intra-topic correlation of <b>${fx((C().key || {}).icc, 4)}</b> (p = ${fx((C().key || {}).icc_p)}).</div>`;
    },
    rebuttal() {
      const rs = C().raise || [], wd = C().withdraw || [];
      const f = (rows, col) => rows.filter(r => !r.name.startsWith("praise")).map(r => ({name: r.name, v: r.odds_ratio, lo: Math.exp(r.ci_lo), hi: Math.exp(r.ci_hi), color: r.odds_ratio >= 1 ? col : BLUE, tip: `<b>${esc(r.name)}</b><br>odds ratio <b>${r.odds_ratio.toFixed(2)}</b><br>95% CI ${Math.exp(r.ci_lo).toFixed(2)} to ${Math.exp(r.ci_hi).toFixed(2)}<br>p = ${r.p.toExponential(1)}`}));
      return `<p class="dlead">Which criticisms can be fixed in the rebuttal, and which ones come before a withdrawal? Odds ratios from logistic regressions on all review tags (log scale, 1 = no effect); the 11 weaknesses are shown, the praise tags are controls in the same model.</p><div class="dgrid">`
        + card("After the rebuttal: does a reviewer signal a raised score?", "Higher odds = the criticism is more often fixed by the authors' answer.", forest(f(rs, GREEN), {ref: 1, log: true, xl: "Odds ratio (log scale)", fmt: v => v.toFixed(2), left: 130}))
        + card("Is the paper withdrawn?", "Higher odds = papers with this criticism are withdrawn more often.", forest(f(wd, RED), {ref: 1, log: true, xl: "Odds ratio (log scale)", fmt: v => v.toFixed(2), left: 130}))
        + `</div>`;
    },
    disagree() {
      const g = C().disagree || {}, ar = g.areas || [], o = g.overall || {}, sp = g.split || [], bn = g.bins || [];
      if (!ar.length) return `<div class="note bad">No disagreement data in this file.</div>`;
      const f3 = v => v.toFixed(3), top = ar[0], low = ar[ar.length - 1], ts = sp[0] || {};
      const nsig = ar.filter(r => r.lo > o.v || r.hi < o.v).length;
      let h = `<p class="dlead">Where do reviewers of the <b>same paper</b> disagree most? For every paper we take the spread (standard deviation) of its reviewers' ratings, then average it over the <b>${ar.length}</b> research areas at tree level ${(C().heatmap || {}).level} (the same areas as the critique heatmap). All ${(o.n || 0).toLocaleString()} papers, baseline run, from the paper-level atlas data.</p><div class="kpis">`
        + kpi("Mean rating spread", f3(o.v), `per paper, 95% CI ${f3(o.lo)} to ${f3(o.hi)}`, PURPLE)
        + kpi("Full agreement", (100 * g.agree_all).toFixed(1) + "%", "of papers: every reviewer gave the same rating", GREEN)
        + kpi("Most divided area", f3(top.v), esc(top.label), RED)
        + kpi("Least divided area", f3(low.v), esc(low.label), BLUE)
        + kpi("Areas that differ", `${nsig} of ${ar.length}`, "CI does not cover the ICLR mean", ORANGE)
        + kpi("Most divisive criticism", esc(ts.name || ""), `+${f3(ts.v || 0)} spread when half the reviewers raise it`, BROWN)
        + `</div><div class="dgrid">`;
      h += `<div class="dcard wide"><h4>Rating disagreement by research area</h4><div class="sub">Red dot = more disagreement than ICLR as a whole, blue = less, purple = no clear difference (95% CI covers the dashed line). Click an area name to open it on the tree.</div>`
        + areaTable(ar, {vname: "Mean spread", ref: o.v, fmt: f3, dfmt: v => (v >= 0 ? "+" : "") + v.toFixed(3), hiCol: RED, loCol: BLUE}) + `</div>`;
      h += card("Which criticism splits the reviewers?", `Extra rating spread when <b>half</b> of a paper's reviewers raise the point and half do not, from the s15 regression (controls: mean rating, number of reviews, all tags${num(g.r2) ? `; R&sup2; = ${fx(g.r2, 3)}` : ""}). Lines are 95% CIs.`,
        forest(sp.map(r => ({name: r.name, v: r.v, lo: r.lo, hi: r.hi, color: r.lo > 0 ? RED : (r.hi < 0 ? BLUE : PURPLE), tip: `<b>${esc(r.name)}</b><br>${sg(r.v)} rating spread<br>95% CI ${r.lo.toFixed(3)} to ${r.hi.toFixed(3)}<br>p = ${pf(r.p)}`})), {ref: 0, xl: "Change in rating spread", fmt: v => sg(v), left: 130}));
      h += card("How much do the reviewers of one paper disagree?", "Share of all papers in each band of rating spread (standard deviation of the reviewers' ratings). For example 0.577 means one of three reviewers is one step away from the other two.",
        vbars(bn.map(b => ({label: b.bin, vals: [{name: `${b.n.toLocaleString()} papers`, v: b.v, color: b.bin.startsWith("0 ") ? GREEN : PURPLE}]})), {yl: "Share of papers", fmt: v => (100 * v).toFixed(1) + "%", yfmt: v => (100 * v).toFixed(0) + "%"}));
      return h + `</div><div class="note">The spread is computed per paper, so it does not depend on how many papers an area has. "Most divided" is the highest mean, not a test against every other area; the dot colour shows which areas differ from ICLR as a whole.</div>`;
    },
    withdrawn() {
      const w = C().withdrawn || {}, ar = w.areas || [], pr = w.profile || [], hs = w.hist || [], c = w.cmp || {};
      if (!ar.length) return `<div class="note bad">No withdrawal data in this file.</div>`;
      const pc = v => (100 * v).toFixed(1) + "%", top = ar[0], low = ar[ar.length - 1];
      const nsig = ar.filter(r => r.lo > w.share || r.hi < w.share).length;
      const cm = (k, f) => c[k] ? `${f(c[k].w)} vs ${f(c[k].a)}` : "";
      let h = `<p class="dlead">How do the <b>${(w.n_w || 0).toLocaleString()}</b> withdrawn papers differ from the <b>${(w.n_a || 0).toLocaleString()}</b> active ones, and which research areas lose the most papers? Withdrawn papers keep their reviews in the snapshot, so both groups are measured the same way. Baseline run, paper-level atlas data.</p><div class="kpis">`
        + kpi("Withdrawn", pc(w.share), `${(w.n_w || 0).toLocaleString()} of ${((w.n_w || 0) + (w.n_a || 0)).toLocaleString()} papers`, RED)
        + kpi("Mean rating", cm("avg_rating", v => v.toFixed(2)), "withdrawn vs active", BLUE)
        + kpi("Authors responded", cm("author_response", pc), "withdrawn vs active", GREEN)
        + kpi("Rating spread", cm("rating_std", v => v.toFixed(3)), "withdrawn vs active", PURPLE)
        + kpi("Most withdrawals", pc(top.v), esc(top.label), ORANGE)
        + kpi("Fewest withdrawals", pc(low.v), esc(low.label), BROWN)
        + `</div><div class="dgrid">`;
      h += `<div class="dcard wide"><h4>Withdrawn share by research area</h4><div class="sub">Red dot = more withdrawals than ICLR as a whole, blue = fewer, purple = no clear difference (Wilson 95% CI covers the dashed line). ${nsig} of ${ar.length} areas differ. Click an area name to open it on the tree.</div>`
        + areaTable(ar, {vname: "Withdrawn", ref: w.share, fmt: pc, dfmt: v => (v >= 0 ? "+" : "") + (100 * v).toFixed(1) + " pts", hiCol: RED, loCol: BLUE}) + `</div>`;
      h += card("What the reviews said: withdrawn vs active", "Mean share of a paper's reviews that raise each point. Sorted by the gap; the number on the right is withdrawn minus active.",
        dumbbell(pr, {names: ["Active", "Withdrawn"], cols: [BLUE, RED], fmt: v => (100 * v).toFixed(1) + "%", dfmt: v => (100 * v).toFixed(1) + " pts", xl: "Share of reviews that raise the point", left: 150}));
      h += card("Ratings of withdrawn and active papers", "Share of each group's papers in each band of mean rating (each group adds up to 100%).",
        vbars(hs.map(b => ({label: b.bin, vals: [{name: `Active (${b.na.toLocaleString()} papers)`, v: b.a, color: BLUE}, {name: `Withdrawn (${b.nw.toLocaleString()} papers)`, v: b.w, color: RED}]})),
          {yl: "Share of papers", fmt: pc, yfmt: v => (100 * v).toFixed(0) + "%", legend: [{name: "Active", color: BLUE}, {name: "Withdrawn", color: RED}]}));
      const rows = [["avg_rating", "Mean rating", v => v.toFixed(3)], ["rating_std", "Rating spread", v => v.toFixed(3)], ["n_reviews", "Reviews per paper", v => v.toFixed(2)], ["avg_confidence", "Reviewer confidence", v => v.toFixed(3)],
        ["review_words", "Review length (words)", v => v.toFixed(0)], ["author_response", "Authors responded", pc], ["n_comments", "Discussion comments", v => v.toFixed(1)], ["crowdedness", "Crowdedness (z)", v => v.toFixed(3)]].filter(r => c[r[0]]);
      h += card("Side by side", "Means per paper. Welch t-test p-values (all papers in each group).",
        `<div class="tblwrap" style="max-height:none"><table class="dt" style="min-width:0"><tr><th>Measure</th><th>Withdrawn</th><th>Active</th><th>p</th></tr>`
        + rows.map(([k, n, f]) => `<tr><td>${n}</td><td class="n" style="color:${RED};font-weight:700">${f(c[k].w)}</td><td class="n" style="color:${BLUE};font-weight:700">${f(c[k].a)}</td><td class="n">${pf(c[k].p)}</td></tr>`).join("") + `</table></div>`);
      return h + `</div><div class="note">These are descriptive differences, not causes. The withdrawal odds ratios that control for all tags at once are in the <b>Rebuttal &amp; withdrawal</b> tab.</div>`;
    },
    heatmap() {
      const hm = C().heatmap || {}, cats = hm.cats || [], nw = hm.n_weak || 0;
      const lim = Math.max(...(hm.lift || []).flat().map(v => Math.abs(v)), 0.1);
      const color = v => { const a = Math.min(1, Math.abs(v) / lim); return v >= 0 ? `rgba(198,40,40,${0.08 + 0.85 * a})` : `rgba(31,79,160,${0.08 + 0.85 * a})`; };
      const sameTree = window.EXTRA && window.EXTRA.md5 && window.EXTRA.md5[window.ROOTS_CUR || "baseline"] === window.EXTRA.md5.baseline;
      let h = `<p class="dlead">For each of the <b>${(hm.areas || []).length}</b> research areas at tree level ${hm.level}, how much more (red) or less (blue) often reviewers raise each point than in the rest of ICLR. Number = lift (rate inside / rate outside). &#9679; = significant after FDR correction. ${sameTree ? "Click an area name to open it on the tree." : "These areas belong to the baseline tree; switch to the baseline or level-aware run to open them on the tree."}</p>`;
      h += `<div class="dcard hm"><table><tr><th style="writing-mode:horizontal-tb;transform:none;height:auto"></th>` + cats.map((c, k) => `<th class="${k === nw ? "sep" : ""}">${esc(c.replace("s_", "+ ").replace("_", " "))}</th>`).join("") + `</tr>`
        + (hm.areas || []).map((a, i) => `<tr><td class="l" data-node="${a.node}" title="Open on the tree">${esc(a.label)} <span class="pill2">${a.size.toLocaleString()}</span></td>`
          + cats.map((c, k) => { const v = hm.lift[i][k], q = hm.q[i][k], L = Math.pow(2, v);
            return `<td class="c ${k === nw ? "sep" : ""}" style="background:${color(v)};color:${Math.abs(v) > lim * 0.55 ? "#fff" : "var(--text)"}" data-tip="<b>${esc(a.label)}</b><br>${esc(c)}: lift <b>${L.toFixed(2)}&times;</b><br>FDR q = ${q < 1e-4 ? q.toExponential(1) : q.toFixed(4)}">${L.toFixed(1)}${q < 0.05 ? "&#9679;" : ""}</td>`; }).join("") + `</tr>`).join("") + `</table>`
        + `<div class="dleg"><span><i style="background:rgba(198,40,40,.8)"></i>raised more often</span><span><i style="background:rgba(31,79,160,.8)"></i>raised less often</span><span>&#9679; significant (q &lt; 0.05)</span><span>left of the black line: weaknesses, right: strengths</span></div></div>`;
      return h;
    },
    judges() {
      const ja = C().judges || [], names = [...new Set(ja.map(j => j.judge_a))];
      const cell = (a, b) => (ja.find(j => j.judge_a === a && j.judge_b === b) || ja.find(j => j.judge_a === b && j.judge_b === a) || {}).spearman;
      let t = `<table class="dt" style="min-width:0"><tr><th></th>${names.map(n => `<th>${esc(n)}</th>`).join("")}</tr>` + names.map(a => `<tr><td><b>${esc(a)}</b></td>${names.map(b => { const v = cell(a, b); return `<td class="n" style="background:rgba(46,125,50,${num(v) ? (v - 0.8) * 4 : 0})">${fx(v, 2)}</td>`; }).join("")}</tr>`).join("") + `</table>`;
      const ta = C().tagagree || [];
      return `<p class="dlead">Do our results depend on one LLM judge? Five judges of different size and family rank the same 1,600 description checks, and three models tag the same 6,000 reviews.</p><div class="dgrid">`
        + card("Spearman agreement between the five judges", "1.00 = identical ranking. q72/q32/q14/q7 = Qwen2.5 sizes, phi4 = Microsoft phi-4.", `<div class="tblwrap" style="max-height:none">${t}</div>`)
        + card("Tag agreement per category (Cohen's kappa)", "Qwen-14B vs Qwen-32B, and Qwen-14B vs the majority of three models.", hbar(ta.map(r => ({name: r.name, v: r.kappa, color: r.type === "weakness" ? RED : GREEN, tip: `<b>${esc(r.name)}</b><br>kappa 14B vs 32B: <b>${r.kappa.toFixed(3)}</b><br>vs majority of 3: ${r.kappa_maj.toFixed(3)}`})), {xl: "Cohen's kappa", left: 150}))
        + `</div>`;
    }
  };

  /* ---------------- dialog ---------------- */
  const TABS = {
    exp: {title: "Experiments: baseline vs w_sem 0.5 vs level-aware", tabs: [["overview", "Overview"], ["metrics", "All metrics"], ["levels", "By tree level"], ["tests", "Significance tests"], ["overlap", "Tree overlap"], ["notes", "Fairness & notes"]], R: EXP},
    conf: {title: "Conference insights: ICLR 2027 through ROOTS", tabs: [["overview", "Overview"], ["rating", "What costs points"], ["rebuttal", "Rebuttal & withdrawal"], ["disagree", "Disagreement"], ["withdrawn", "Withdrawn vs active"], ["heatmap", "Critique heatmap"], ["judges", "Judges & agreement"]], R: CONF}
  };
  let cur = {d: "exp", t: "overview"};
  const dash = $("dash");
  function render() {
    const D = TABS[cur.d]; $("dtitle").textContent = D.title;
    $("dtabs").innerHTML = D.tabs.map(([k, n]) => `<button type="button" data-dt="${k}" class="${k === cur.t ? "on" : ""}">${n}</button>`).join("");
    try { $("dbody").innerHTML = D.R[cur.t](); } catch (e) { $("dbody").innerHTML = `<div class="note bad">Could not draw this view: ${esc(String(e))}</div>`; }
    $("dbody").scrollTop = 0;
    const mf = $("mf"); if (mf) mf.oninput = () => { const v = mf.value.trim().toLowerCase(); document.querySelectorAll("#mtab tr[data-f]").forEach(tr => tr.style.display = !v || tr.dataset.f.includes(v) ? "" : "none"); };
  }
  function open(d, t) { cur = {d, t: t || "overview"}; render(); dash.classList.add("on"); dash.setAttribute("aria-hidden", "false"); }
  function close() { dash.classList.remove("on"); dash.setAttribute("aria-hidden", "true"); hideTip(); }
  document.addEventListener("click", e => {
    const b = e.target.closest("[data-dash]"); if (b) { e.preventDefault(); if (!window.EXTRA) return; open(b.dataset.dash); return; }
    if (!dash.classList.contains("on")) return;
    const tb = e.target.closest("[data-dt]"); if (tb) { cur.t = tb.dataset.dt; render(); return; }
    const nd = e.target.closest("td[data-node]"); if (nd) { const run = new URLSearchParams(location.search).get("run") || "baseline"; const ok = window.EXTRA.md5[run] === window.EXTRA.md5.baseline;
      if (ok && window.ROOTS_SELECT) { close(); window.ROOTS_SELECT(+nd.dataset.node); } else location.href = location.pathname + "?run=baseline#node=" + nd.dataset.node; return; }
    if (e.target === dash || e.target.closest("[data-dclose]")) close();
  });
  window.addEventListener("keydown", e => { if (dash.classList.contains("on")) { if (e.key === "Escape") { e.preventDefault(); close(); } e.stopPropagation(); } }, true);
})();
