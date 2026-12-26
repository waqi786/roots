/* ROOTS viewer: the Conference insights dashboard.
   Every number comes from window.EXTRA, which viewer/make_viewer.py fills from the repository files. */
(function () {
  "use strict";
  const $ = id => document.getElementById(id);
  const esc = s => String(s == null ? "" : s).replace(/[&<>"']/g, c => ({"&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;"}[c]));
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
    const W = 620, rh = o.rh || 26, bh = o.bh || rh - 8, fs = o.fs || 11.5, x0 = o.left || 210, x1 = W - 70, H = rows.length * rh + 40, vals = rows.map(r => r.v);
    const lo = Math.min(0, ...vals), hi = Math.max(...vals) * 1.05 || 1, X = v => x0 + (v - lo) / (hi - lo) * (x1 - x0);
    let s = `<line x1="${X(0)}" x2="${X(0)}" y1="6" y2="${H - 28}" stroke="var(--text)" stroke-width="1.4"/>`;
    rows.forEach((r, k) => { const y = 10 + k * rh + (rh - 8 - bh) / 2, xa = X(Math.min(0, r.v)), xb = X(Math.max(0, r.v));
      s += `<text x="${x0 - 8}" y="${y + bh / 2 + fs * 0.36}" font-size="${fs}" text-anchor="end" fill="var(--text)">${esc(r.name)}</text>`;
      s += `<rect x="${xa}" y="${y}" width="${Math.max(1.5, xb - xa)}" height="${bh}" rx="3" fill="${r.color}" stroke="#000" stroke-width="1.2" data-tip="${esc(r.tip || r.name + ": " + r.v.toFixed(3))}"/>`;
      s += `<text x="${xb + 6}" y="${y + bh / 2 + fs * 0.36}" font-size="${fs - 0.5}" font-weight="700" fill="var(--text)" font-family="JetBrains Mono, Consolas, monospace">${o.fmt ? o.fmt(r.v) : r.v.toFixed(3)}</text>`; });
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
    const all = groups.flatMap(g => g.vals.map(v => v.v)); const hi = o.max || Math.max(...all) * 1.22, lo = 0;
    const gw = (x1 - x0) / groups.length, n = groups[0].vals.length, bw = Math.min(46, gw * 0.78 / n);
    let s = axis(x0, x1, y0, y1, lo, hi, 4, null, null, o.yl, o.yfmt);
    groups.forEach((g, gi) => { const cx = x0 + gw * (gi + 0.5);
      g.vals.forEach((v, k) => { const x = cx + (k - n / 2) * bw, y = y1 - (v.v - lo) / (hi - lo) * (y1 - y0);
        s += `<rect x="${x}" y="${y}" width="${bw - 2}" height="${y1 - y}" fill="${v.color}" stroke="#000" stroke-width="1.3" data-tip="<b>${esc(v.name)}</b><br>${esc(g.label)}: <b>${(o.fmt || (z => z.toFixed(3)))(v.v)}</b>"/>`;
        const tx = x + (bw - 2) / 2, lab = (o.fmt || (z => z.toFixed(3)))(v.v);
        s += bw < 34 ? `<text transform="translate(${tx + 3.5},${y - 5}) rotate(-90)" font-size="10" font-weight="700" fill="var(--text)">${lab}</text>`
                     : (y - y0 < 16 ? `<text x="${tx}" y="${y + 15}" font-size="10" font-weight="700" text-anchor="middle" fill="#fff">${lab}</text>` : `<text x="${tx}" y="${y - 5}" font-size="10" font-weight="700" text-anchor="middle" fill="var(--text)">${lab}</text>`); });
      s += `<text x="${cx}" y="${y1 + 17}" font-size="11.5" font-weight="650" text-anchor="middle" fill="var(--text)">${esc(g.label)}</text>`; });
    return `<svg viewBox="0 0 ${W} ${H}" role="img" aria-label="${esc(o.yl || "bars")}">${s}</svg>` + (o.legend ? legend(o.legend) : "");
  }
  const card = (title, sub, body) => `<div class="dcard"><h4>${title}</h4>${sub ? `<div class="sub">${sub}</div>` : ""}${body}</div>`;
  const kpi = (k, v, s, c) => `<div class="kpi" style="--kc:${c || "var(--accent)"}"><div class="k">${k}</div><div class="v">${v}</div><div class="s">${s}</div></div>`;

  /* area table: one row per research area, dot + 95% CI against a dashed reference line; area names open the topic on the tree */
  function areaTable(rows, o) {
    const vals = rows.flatMap(r => [r.lo, r.hi]).concat([o.ref]); const [lo, hi] = nice(Math.min(...vals), Math.max(...vals), 0.06);
    const P = v => (100 * (v - lo) / (hi - lo)).toFixed(2) + "%";
    return `<div class="tblwrap" style="max-height:none"><table class="dt atab"><tr><th>${esc(o.area || "Research area")}</th><th>Papers</th><th>${esc(o.vname)}</th><th>vs ICLR</th><th>95% CI (dashed = all ICLR ${esc(o.fmt(o.ref))})</th></tr>`
      + rows.map(r => { const d = r.v - o.ref, sig = r.lo > o.ref || r.hi < o.ref;
        return `<tr data-tip="<b>${esc(r.label)}</b><br>${esc(o.vname)}: <b>${o.fmt(r.v)}</b><br>95% CI ${o.fmt(r.lo)} to ${o.fmt(r.hi)}<br>${r.size.toLocaleString()} papers${sig ? "<br>differs from all ICLR" : "<br>close to all ICLR"}">`
          + `<td class="l" data-node="${r.node}" title="Open on the tree">${esc(r.label)}</td><td class="n">${r.size.toLocaleString()}</td><td class="n"><b>${o.fmt(r.v)}</b></td>`
          + `<td class="n"><span class="dif ${sig ? (d > 0 ? (o.upc || "up") : (o.dnc || "dn")) : ""}">${o.dfmt(d)}</span></td>`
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
      let h = `<p class="dlead">The whole of ICLR 2027 as seen by ROOTS. Review snapshot: <b>${esc(d.snapshot || "")}</b>. Every number is from <span class="tsrc">results/results.json</span> and <span class="tsrc">results/tables/</span>.</p><div class="kpis">`
        + kpi("Papers", (d.n_papers || 0).toLocaleString(), `${(d.n_active || 0).toLocaleString()} active, ${(d.n_withdrawn || 0).toLocaleString()} withdrawn`, BLUE)
        + kpi("Reviews", (d.n_reviews || 0).toLocaleString(), `${(d.mean_reviews_per_paper || 0).toFixed(2)} per paper`, GREEN)
        + kpi("Discussion comments", (d.n_comments || 0).toLocaleString(), `${(d.papers_with_author_response || 0).toLocaleString()} papers with an author response`, ORANGE)
        + kpi("Tree", "16 levels", `${(d.n_papers - 1 || 0).toLocaleString()} described topics`, PURPLE)
        + kpi("Review tags", "19", "11 kinds of criticism and 8 kinds of praise per review", BROWN)
        + kpi("Tags explain", (100 * (k.r2 || 0)).toFixed(1) + "%", "of review-rating variance", RED)
        + kpi("Rating signal", "15 of 15", "tree levels, permutation p = 0.001", GREEN)
        + `</div><div class="dgrid">`;
      const pv = C().prevalence || [];
      h += card("How often each criticism and praise appears", "Share of all 126,315 reviews. Red = weakness, green = strength.", hbar(pv.map(p => ({name: p.name, v: p.v, color: p.type === "weakness" ? RED : GREEN, tip: `<b>${esc(p.name)}</b><br>${(100 * p.v).toFixed(1)}% of reviews`})), {fmt: v => (100 * v).toFixed(1) + "%", xl: "Share of reviews", left: 150}));
      const ds = C().discussion || {};
      const dr = [["share_with_author_response", "Authors responded", BLUE], ["share_with_reviewer_reply", "A reviewer replied", PURPLE], ["share_with_raise_signal", "A reviewer signals a raised score", GREEN],
        ["share_with_keep_signal", "A reviewer keeps the score", ORANGE], ["edited_reviews_share", "Reviews edited after posting", BROWN]].filter(r => num(ds[r[0]]));
      if (dr.length) h += card("The discussion phase at a glance", "Share of papers (of reviews for the last bar).",
        hbar(dr.map(([k, n, c]) => ({name: n, v: ds[k], color: c, tip: `<b>${esc(n)}</b><br>${(100 * ds[k]).toFixed(1)}%`})), {fmt: v => (100 * v).toFixed(1) + "%", xl: "Share", left: 230, rh: 96, bh: 50, fs: 14}));
      return h + `</div>`;
    },
    rating() {
      const cf = C().coef || [];
      let h = `<p class="dlead">A regression of each review's rating on its tags (with area fixed effects, ${(C().key || {}).n_reviews ? (C().key.n_reviews).toLocaleString() : ""} reviews). Each dot is the change in rating when a review raises that point; lines are 95% CIs.</p><div class="dgrid one">`;
      h += card("Which criticism costs points, which praise earns them", `R&sup2; = <b>${fx((C().key || {}).r2)}</b>. Red = weakness, green = praise.`,
        forest(cf.map(c => ({name: c.name, v: c.coef, lo: c.ci_lo, hi: c.ci_hi, color: c.coef < 0 ? RED : GREEN, tip: `<b>${esc(c.name)}</b><br>${sg(c.coef)} rating points<br>95% CI ${c.ci_lo.toFixed(3)} to ${c.ci_hi.toFixed(3)}<br>p = ${c.p.toExponential(1)}`})), {ref: 0, xl: "Change in review rating", fmt: v => sg(v), left: 160}));
      return h + `</div><div class="note">The rating signal of the tree is significant at <b>all 15</b> levels tested (permutation p = 0.001, the smallest possible with 1,000 permutations).</div>`;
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
      let h = `<p class="dlead">Where do reviewers of the <b>same paper</b> disagree most? For every paper we take the spread (standard deviation) of its reviewers' ratings, then average it over the <b>${ar.length}</b> research areas at tree level ${(C().heatmap || {}).level} (the same areas as the critique heatmap). All ${(o.n || 0).toLocaleString()} papers.</p><div class="kpis">`
        + kpi("Mean rating spread", f3(o.v), `per paper, 95% CI ${f3(o.lo)} to ${f3(o.hi)}`, PURPLE)
        + kpi("Full agreement", (100 * g.agree_all).toFixed(1) + "%", "of papers: every reviewer gave the same rating", GREEN)
        + kpi("Most divided area", f3(top.v), esc(top.label), RED)
        + kpi("Least divided area", f3(low.v), esc(low.label), BLUE)
        + kpi("Areas that differ", `${nsig} of ${ar.length}`, "CI does not cover the ICLR mean", ORANGE)
        + kpi("Most divisive criticism", esc(ts.name || ""), `+${f3(ts.v || 0)} spread when half the reviewers raise it`, BROWN)
        + `</div><div class="dgrid">`;
      h += `<div class="dcard wide"><h4>Rating disagreement by research area</h4><div class="sub">Red dot = more disagreement than ICLR as a whole, blue = less, purple = no clear difference (95% CI covers the dashed line). Click an area name to open it on the tree.</div>`
        + areaTable(ar, {vname: "Mean spread", ref: o.v, fmt: f3, dfmt: v => (v >= 0 ? "+" : "") + v.toFixed(3), hiCol: RED, loCol: BLUE}) + `</div>`;
      h += card("Which criticism splits the reviewers?", `Extra rating spread when <b>half</b> of a paper's reviewers raise the point and half do not, from a regression (controls: mean rating, number of reviews, all tags). Lines are 95% CIs.`,
        forest(sp.map(r => ({name: r.name, v: r.v, lo: r.lo, hi: r.hi, color: r.lo > 0 ? RED : (r.hi < 0 ? BLUE : PURPLE), tip: `<b>${esc(r.name)}</b><br>${sg(r.v)} rating spread<br>95% CI ${r.lo.toFixed(3)} to ${r.hi.toFixed(3)}<br>p = ${pf(r.p)}`})), {ref: 0, xl: "Change in rating spread", fmt: v => sg(v), left: 130}));
      h += card("How much do the reviewers of one paper disagree?", "Share of all papers in each band of rating spread (standard deviation of the reviewers' ratings). For example 0.577 means one of three reviewers is one step away from the other two.",
        vbars(bn.map(b => ({label: b.bin, vals: [{name: `${b.n.toLocaleString()} papers`, v: b.v, color: b.bin.startsWith("0 ") ? GREEN : PURPLE}]})), {yl: "Share of papers", fmt: v => (100 * v).toFixed(1) + "%", yfmt: v => (100 * v).toFixed(0) + "%"}));
      return h + `</div><div class="note">The spread is computed per paper, so it does not depend on how many papers an area has. The dot colour shows which areas differ from ICLR as a whole.</div>`;
    },
    withdrawn() {
      const w = C().withdrawn || {}, ar = w.areas || [], pr = w.profile || [], hs = w.hist || [], c = w.cmp || {};
      if (!ar.length) return `<div class="note bad">No withdrawal data in this file.</div>`;
      const pc = v => (100 * v).toFixed(1) + "%", top = ar[0], low = ar[ar.length - 1];
      const nsig = ar.filter(r => r.lo > w.share || r.hi < w.share).length;
      const cm = (k, f) => c[k] ? `${f(c[k].w)} vs ${f(c[k].a)}` : "";
      let h = `<p class="dlead">How do the <b>${(w.n_w || 0).toLocaleString()}</b> withdrawn papers differ from the <b>${(w.n_a || 0).toLocaleString()}</b> active ones, and which research areas lose the most papers? Withdrawn papers keep their reviews in the snapshot, so both groups are measured the same way.</p><div class="kpis">`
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
      return h + `</div><div class="note">The withdrawal odds ratios that control for all tags at once are in the <b>Rebuttal &amp; withdrawal</b> tab.</div>`;
    },
    accept() {
      const a = C().accept || {}, ar = a.areas || [], f = a.forecast || {};
      if (!ar.length) return `<div class="note bad">No decision data in this file.</div>`;
      const pc = v => (100 * v).toFixed(1) + "%", top = ar[0], low = ar[ar.length - 1], nd = (a.n_acc || 0) + (a.n_rej || 0);
      const nsig = ar.filter(r => r.lo > a.rate || r.hi < a.rate).length;
      let h = `<p class="dlead">The official ICLR 2027 decisions (OpenReview, ${esc(a.date || "")}) on the ROOTS tree. <b>${(a.n_acc || 0).toLocaleString()}</b> papers were accepted and <b>${(a.n_rej || 0).toLocaleString()}</b> rejected. Shares below are of decided papers (accepted or rejected); withdrawn and desk-rejected papers are left out. Choose <b>Accepted share</b> in the colour menu to see it on every topic of the tree.</p><div class="kpis">`
        + kpi("Accepted", pc(a.rate), `${(a.n_acc || 0).toLocaleString()} of ${nd.toLocaleString()} decided papers`, GREEN)
        + kpi("Rejected", (a.n_rej || 0).toLocaleString(), `${(a.n_wd || 0).toLocaleString()} withdrawn and ${(a.n_desk || 0).toLocaleString()} desk-rejected not counted`, RED)
        + kpi("Mean rating", a.rating ? `${a.rating.a.toFixed(2)} vs ${a.rating.r.toFixed(2)}` : "", "accepted vs rejected", BLUE)
        + kpi("Forecast AUC", num(f.auc) ? f.auc.toFixed(3) : "", `ROOTS tree-calibrated rating, made 30 November`, PURPLE)
        + kpi("Highest acceptance", pc(top.v), esc(top.label), ORANGE)
        + kpi("Lowest acceptance", pc(low.v), esc(low.label), BROWN)
        + `</div><div class="dgrid">`;
      h += `<div class="dcard wide"><h4>Accepted share by research area</h4><div class="sub">Green dot = accepted more often than ICLR as a whole, red = less often, purple = no clear difference (Wilson 95% CI covers the dashed line). ${nsig} of ${ar.length} areas differ. Papers = decided papers in the area. Click an area name to open it on the tree.</div>`
        + areaTable(ar, {vname: "Accepted", ref: a.rate, fmt: pc, dfmt: v => (v >= 0 ? "+" : "") + (100 * v).toFixed(1) + " pts", hiCol: GREEN, loCol: RED, upc: "dn", dnc: "up"}) + `</div>`;
      const bn = a.bins || [];
      h += card("Accepted share by mean review rating", "Share of decided papers accepted in each band of mean rating (ICLR 2027 scale 1-4). Hover a bar for the number of papers.",
        vbars(bn.map(b => ({label: b.bin, vals: [{name: `${b.n.toLocaleString()} papers, 95% CI ${pc(b.lo)} to ${pc(b.hi)}`, v: b.v, color: b.v >= 0.5 ? GREEN : (b.v >= 0.15 ? ORANGE : RED)}]})),
          {yl: "Accepted share", fmt: pc, yfmt: v => (100 * v).toFixed(0) + "%", max: 1}));
      const rb = a.rebut || [];
      h += card("Rebuttal and acceptance", "Accepted share for papers with and without an author response, and when a reviewer wrote that they raise the score.",
        hbar(rb.map((r, k) => ({name: r.name, v: r.v, color: [RED, BLUE, ORANGE, GREEN][k], tip: `<b>${esc(r.name)}</b><br>accepted <b>${pc(r.v)}</b><br>95% CI ${pc(r.lo)} to ${pc(r.hi)}<br>${r.n.toLocaleString()} decided papers`})),
          {fmt: pc, xl: "Accepted share", left: 230, rh: 34}));
      h += card("What the reviews said: accepted vs rejected", "Mean share of a paper's reviews that raise each point. Sorted by the gap; the number on the right is accepted minus rejected.",
        dumbbell(a.profile || [], {names: ["Rejected", "Accepted"], cols: [RED, GREEN], fmt: v => (100 * v).toFixed(1) + "%", dfmt: v => (100 * v).toFixed(1) + " pts", xl: "Share of reviews that raise the point", left: 150}));
      if (f.roc) {
        const W = 620, H = 360, x0 = 70, x1 = W - 20, y0 = 16, y1 = H - 56, X = v => x0 + v * (x1 - x0), Y = v => y1 - v * (y1 - y0);
        let s = axis(x0, x1, y0, y1, 0, 1, 4, null, "False positive rate (rejected papers ranked above the cut)", "True positive rate", v => v.toFixed(2));
        [0, 0.25, 0.5, 0.75, 1].forEach(v => { s += `<text x="${X(v)}" y="${y1 + 17}" font-size="11" text-anchor="middle" fill="var(--muted)">${v.toFixed(2)}</text>`; });
        s += `<line x1="${X(0)}" y1="${Y(0)}" x2="${X(1)}" y2="${Y(1)}" stroke="var(--text)" stroke-width="1.4" stroke-dasharray="5 4"/>`;
        const pts = [[0, 0]].concat(f.roc).concat([[1, 1]]);
        s += `<path d="M${pts.map(q => X(q[0]).toFixed(1) + "," + Y(q[1]).toFixed(1)).join("L")}L${X(1)},${Y(0)}L${X(0)},${Y(0)}Z" fill="rgba(106,61,154,.14)"/>`;
        s += `<polyline points="${pts.map(q => X(q[0]).toFixed(1) + "," + Y(q[1]).toFixed(1)).join(" ")}" fill="none" stroke="${PURPLE}" stroke-width="3"/>`;
        s += `<text x="${X(0.55)}" y="${Y(0.3)}" font-size="15" font-weight="800" fill="${PURPLE}">AUC ${f.auc.toFixed(3)}</text><text x="${X(0.55)}" y="${Y(0.3) + 18}" font-size="11.5" fill="var(--text)">95% CI ${f.lo.toFixed(3)} to ${f.hi.toFixed(3)}</text>`;
        const c = f.cm || {};
        h += card("Did the pre-registered forecast get it right?", `On 30 November, before any decision, ROOTS ranked every active paper by its tree-calibrated rating and marked the top 32% as accept. The forecast file was locked with a SHA-256 hash that was made public; the file we score today has the same hash${f.match ? " (checked)" : ""}. Scored on ${(f.n || 0).toLocaleString()} decided papers.`,
          `<svg viewBox="0 0 ${W} ${H}" role="img" aria-label="ROC curve of the forecast">${s}</svg>`
          + `<div class="tblwrap" style="max-height:none;margin-top:8px"><table class="dt" style="min-width:0"><tr><th></th><th>Really accepted</th><th>Really rejected</th></tr>`
          + `<tr><td><b>Forecast: accept</b></td><td class="n" style="color:${GREEN};font-weight:800">${(c.tp || 0).toLocaleString()}</td><td class="n" style="color:${RED};font-weight:700">${(c.fp || 0).toLocaleString()}</td></tr>`
          + `<tr><td><b>Forecast: reject</b></td><td class="n" style="color:${RED};font-weight:700">${(c.fn || 0).toLocaleString()}</td><td class="n" style="color:${GREEN};font-weight:800">${(c.tn || 0).toLocaleString()}</td></tr></table></div>`
          + `<div class="dleg"><span>Accuracy <b>&nbsp;${pc(f.acc)}</b></span><span>Precision <b>&nbsp;${pc(f.prec)}</b></span><span>Recall <b>&nbsp;${pc(f.rec)}</b></span><span>F1 <b>&nbsp;${f.f1.toFixed(3)}</b></span></div>`);
      }
      return h + `</div><div class="note">Decisions were read from the official Decision notes on OpenReview. The forecast file, its hash and the scoring script are in <span class="tsrc">results/forecast/</span> and <span class="tsrc">dec16/score_forecast.py</span>.</div>`;
    },
    heatmap() {
      const hm = C().heatmap || {}, cats = hm.cats || [], nw = hm.n_weak || 0;
      const lim = Math.max(...(hm.lift || []).flat().map(v => Math.abs(v)), 0.1);
      const color = (v, k) => { const a = Math.min(1, Math.abs(v) / lim), bad = k < nw ? v >= 0 : v < 0; return bad ? `rgba(198,40,40,${0.08 + 0.85 * a})` : `rgba(31,79,160,${0.08 + 0.85 * a})`; };
      let h = `<p class="dlead">For each of the <b>${(hm.areas || []).length}</b> research areas at tree level ${hm.level}, how much more or less often reviewers raise each point than in the rest of ICLR. <b>Red = worse</b> (more criticism or less praise), <b>blue = better</b> (less criticism or more praise). Number = lift (rate inside / rate outside). &#9679; = significant after FDR correction. Click an area name to open it on the tree.</p>`;
      h += `<div class="dcard hm"><table><tr><th style="writing-mode:horizontal-tb;transform:none;height:auto"></th>` + cats.map((c, k) => `<th class="${k === nw ? "sep" : ""}">${esc(c.replace("s_", "+ ").replace("_", " "))}</th>`).join("") + `</tr>`
        + (hm.areas || []).map((a, i) => `<tr><td class="l" data-node="${a.node}" title="Open on the tree">${esc(a.label)} <span class="pill2">${a.size.toLocaleString()}</span></td>`
          + cats.map((c, k) => { const v = hm.lift[i][k], q = hm.q[i][k], L = Math.pow(2, v);
            return `<td class="c ${k === nw ? "sep" : ""}" style="background:${color(v, k)};color:${Math.abs(v) > lim * 0.55 ? "#fff" : "var(--text)"}" data-tip="<b>${esc(a.label)}</b><br>${esc(c)}: lift <b>${L.toFixed(2)}&times;</b><br>FDR q = ${q < 1e-4 ? q.toExponential(1) : q.toFixed(4)}">${L.toFixed(1)}${q < 0.05 ? "&#9679;" : ""}</td>`; }).join("") + `</tr>`).join("") + `</table>`
        + `<div class="dleg"><span><i style="background:rgba(198,40,40,.8)"></i>worse: more criticism / less praise</span><span><i style="background:rgba(31,79,160,.8)"></i>better: less criticism / more praise</span><span>&#9679; significant (q &lt; 0.05)</span><span>left of the black line: weaknesses, right: strengths</span></div></div>`;
      return h;
    }
  };

  /* ---------------- dialog ---------------- */
  const TABS = {
    conf: {title: "Conference insights: ICLR 2027 through ROOTS", tabs: [["overview", "Overview"], ["rating", "What costs points"], ["rebuttal", "Rebuttal & withdrawal"], ["disagree", "Disagreement"], ["accept", "Acceptance decisions"], ["withdrawn", "Withdrawn vs active"], ["heatmap", "Critique heatmap"], ["hype", "Hype Trend"]], R: CONF}
  };
  let cur = {d: "conf", t: "overview"};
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
    const b = e.target.closest("[data-dash]"); if (b) { e.preventDefault(); if (!window.EXTRA) return; open(b.dataset.dash, b.dataset.dtab); return; }
    if (!dash.classList.contains("on")) return;
    const tb = e.target.closest("[data-dt]"); if (tb) { cur.t = tb.dataset.dt; render(); return; }
    const nd = e.target.closest("td[data-node]"); if (nd) { if (window.ROOTS_SELECT) { close(); window.ROOTS_SELECT(+nd.dataset.node); } return; }
    if (e.target === dash || e.target.closest("[data-dclose]")) close();
  });
  window.addEventListener("keydown", e => { if (dash.classList.contains("on")) { if (e.key === "Escape") { e.preventDefault(); close(); } e.stopPropagation(); } }, true);
  /* ---------------- Hype Trend tab ---------------- */
  const HY = () => EX().hype || null;
  const HS = {lv: null, focus: null, paper: null, q: "", sx: "slope"};
  const TCOLOR = {rising: GREEN, new: ORANGE, stable: BLUE, declining: RED};
  const TNAME = {rising: "Rising", new: "New", stable: "Stable", declining: "Declining"};
  const sp = v => v >= 10 ? v.toFixed(1) : v.toPrecision(2);
  const pct = s => (s >= 0 ? "+" : "") + ((Math.pow(2, s) - 1) * 100).toFixed(0) + "%";
  function hyLevel() { const h = HY(); if (!HS.lv) HS.lv = String(h.main_level); return h.levels[HS.lv]; }
  function spark(sh, color, w = 96, hgt = 28) {
    const lo = Math.min(...sh), hi = Math.max(...sh), r = (hi - lo) || hi || 1, n = sh.length;
    const X = i => 4 + i * (w - 8) / (n - 1), Y = v => hgt - 4 - (v - lo) / r * (hgt - 8);
    return `<svg class="spk" viewBox="0 0 ${w} ${hgt}" width="${w}" height="${hgt}" aria-hidden="true"><polyline fill="none" stroke="${color}" stroke-width="2.2" points="${sh.map((v, i) => X(i) + "," + Y(v)).join(" ")}"/>`
      + sh.map((v, i) => `<circle cx="${X(i)}" cy="${Y(v)}" r="${i === n - 1 ? 3.2 : 2.2}" fill="${color}" stroke="#000" stroke-width="${i === n - 1 ? 1 : 0.6}"/>`).join("") + `</svg>`;
  }
  function trendPill(t) { return `<span class="tpill" style="--tc:${TCOLOR[t]}">${TNAME[t]}</span>`; }
  function shareChart(L, k, years) {
    const sh = L.sh[k], n = L.n[k], c = TCOLOR[L.trend[k]];
    const W = 560, H = 230, x0 = 58, x1 = W - 16, y0 = 16, y1 = H - 46;
    const [lo, hi] = nice(Math.min(...sh), Math.max(...sh), 0.18), Y = v => y1 - (v - lo) / (hi - lo) * (y1 - y0), X = i => x0 + (i + 0.5) / years.length * (x1 - x0);
    let s = axis(x0, x1, y0, y1, lo, hi, 4, null, "ICLR year", "Share of papers (%)", v => v.toFixed(2));
    years.forEach((y, i) => { s += `<text x="${X(i)}" y="${y1 + 17}" font-size="11.5" text-anchor="middle" fill="var(--muted)">${y}</text>`; });
    s += `<polyline fill="none" stroke="${c}" stroke-width="2.8" points="${sh.map((v, i) => X(i) + "," + Y(v)).join(" ")}"/>`;
    sh.forEach((v, i) => { s += `<circle cx="${X(i)}" cy="${Y(v)}" r="6" fill="${c}" stroke="#000" stroke-width="1.4" data-tip="<b>ICLR ${years[i]}</b><br>${v.toFixed(2)}% of papers<br>${n[i].toLocaleString()} papers"/>`
      + `<text x="${X(i)}" y="${Y(v) - 11}" font-size="10.5" font-weight="700" text-anchor="middle" fill="var(--text)">${n[i].toLocaleString()}</text>`; });
    return `<svg viewBox="0 0 ${W} ${H}" role="img" aria-label="Share of papers per year">${s}</svg><div class="sub" style="margin-top:2px">Numbers above the dots = papers in this topic that year (accepted or rejected).</div>`;
  }
  function focusCard(h, L, k) {
    const rz = L.rz[k], y = h.years, t = L.trend[k];
    const rtxt = rz == null ? "n/a" : `${rz >= 0 ? "+" : ""}${rz.toFixed(2)} SD`;
    const paper = HS.paper != null && typeof DATA !== "undefined" && DATA ? DATA.label[HS.paper] : "";
    return `<div class="dcard hyfocus" id="hyfocus" style="--tc:${TCOLOR[t]}">`
      + (paper ? `<div class="hypaper">Your paper: <b>${esc(paper)}</b></div>` : "")
      + `<h4>${esc(L.label[k])} ${trendPill(t)}</h4>`
      + `<div class="hyrow"><div class="hystat"><div class="k">Growth score</div><div class="v" style="color:${TCOLOR[t]}">${pct(L.slope[k])} <small>per year</small></div><div class="s">95% CI ${pct(L.lo[k])} to ${pct(L.hi[k])}</div></div>`
      + `<div class="hystat"><div class="k">Share of ICLR</div><div class="v">${sp(L.sh[k][0])}% <small>to</small> ${sp(L.sh[k][y.length - 1])}%</div><div class="s">${y[0]} to ${y[y.length - 1]}</div></div>`
      + `<div class="hystat"><div class="k">ICLR 2027 rating</div><div class="v">${rtxt}</div><div class="s">mean review score vs all ICLR 2027 papers</div></div></div>`
      + `<div class="hychart">${shareChart(L, k, y)}</div>`
      + `<div class="hyact"><button type="button" class="rb" data-hyopen="${L.node[k]}">Open this topic on the tree</button></div></div>`;
  }
  function hyRows(L, idx) {
    return `<table class="dt hyt"><tr><th>Topic</th><th>2023 to 2027</th><th class="n">Growth score</th></tr>` + idx.map(k =>
      `<tr data-hyk="${k}" class="${HS.focus === k ? "on" : ""}"><td class="l">${esc(L.label[k])}<div class="hysub">${trendPill(L.trend[k])} ${L.n[k][4].toLocaleString()} papers in 2027</div></td><td>${spark(L.sh[k], TCOLOR[L.trend[k]])}</td><td class="n" style="color:${TCOLOR[L.trend[k]]};font-weight:800">${pct(L.slope[k])}</td></tr>`).join("") + `</table>`;
  }
  function hyScatter(h, L) {
    const W = 620, H = 380, x0 = 70, x1 = W - 18, y0 = 16, y1 = H - 56;
    const ks = L.slope.map((_, k) => k).filter(k => L.rz[k] != null && L.size[k] >= 4);
    const xv = HS.sx === "g" ? L.g : L.slope, xs = ks.map(k => xv[k]), ys = ks.map(k => L.rz[k]);   // x on a log2 scale, labelled in %
    const [xl, xh] = nice(Math.min(...xs), Math.max(...xs), 0.08), [yl, yh] = nice(Math.min(...ys), Math.max(...ys), 0.1);
    const X = v => x0 + (v - xl) / (xh - xl) * (x1 - x0), Y = v => y1 - (v - yl) / (yh - yl) * (y1 - y0);
    let s = axis(x0, x1, y0, y1, yl, yh, 5, null, HS.sx === "g" ? "Growth in share from ICLR 2026 to 2027 (log scale)" : "Growth score: growth in share per year, 2023 to 2027 (log scale)", "ICLR 2027 rating (z)", v => v.toFixed(2));
    for (let j = 0; j <= 5; j++) { const v = xl + (xh - xl) * j / 5; s += `<text x="${X(v)}" y="${y1 + 17}" font-size="11" text-anchor="middle" fill="var(--muted)">${pct(v)}</text>`; }
    if (xl < 0 && xh > 0) s += `<line x1="${X(0)}" x2="${X(0)}" y1="${y0}" y2="${y1}" stroke="var(--text)" stroke-dasharray="4 3" stroke-width="1.2"/>`;
    if (yl < 0 && yh > 0) s += `<line x1="${x0}" x2="${x1}" y1="${Y(0)}" y2="${Y(0)}" stroke="var(--text)" stroke-dasharray="4 3" stroke-width="1.2"/>`;
    const mx = xs.reduce((a, b) => a + b, 0) / xs.length, my = ys.reduce((a, b) => a + b, 0) / ys.length;
    const b = xs.reduce((a, v, i) => a + (v - mx) * (ys[i] - my), 0) / xs.reduce((a, v) => a + (v - mx) ** 2, 0);
    s += `<line x1="${X(xl)}" x2="${X(xh)}" y1="${Y(my + b * (xl - mx))}" y2="${Y(my + b * (xh - mx))}" stroke="${PURPLE}" stroke-width="2.4"/>`;
    ks.forEach((k, j) => { const on = HS.focus === k;
      s += `<circle cx="${X(xs[j])}" cy="${Y(ys[j])}" r="${on ? 8 : 5}" fill="${TCOLOR[L.trend[k]]}" stroke="#000" stroke-width="${on ? 2.2 : 1.1}" data-hyk="${k}" style="cursor:pointer" data-tip="<b>${esc(L.label[k])}</b><br>growth score <b>${pct(L.slope[k])}</b> per year<br>2026 to 2027 <b>${pct(L.g[k])}</b><br>2027 rating z <b>${ys[j].toFixed(2)}</b><br>${TNAME[L.trend[k]]}"/>`; });
    return `<svg viewBox="0 0 ${W} ${H}" role="img" aria-label="Growth score against rating">${s}</svg>`
      + `<div class="dleg">${Object.keys(TCOLOR).map(t => `<span><i style="background:${TCOLOR[t]}"></i>${TNAME[t]}</span>`).join("")}<span><i style="background:${PURPLE};height:3px;border-radius:0"></i>straight-line fit</span></div>`;
  }
  /* ---------------- trend curve for a selected topic (topic panel of the tree) ---------------- */
  const YC = [PURPLE, BROWN, ORANGE, GREEN, BLUE], FCC = RED;
  const TRC = ["", "rising", "new", "stable", "declining"];
  window.ROOTS_TREND = function (i, v) {
    const h = HY(); if (!h || !h.nodes) return "";
    const Nd = h.nodes, isP = i !== v;
    const PAR = typeof DATA !== "undefined" && DATA ? DATA.par : null;
    if (isP && PAR) while (Nd.n[4][v - Nd.offset] < 50 && PAR[v] >= 0) v = PAR[v];   // a paper: use its smallest topic with 50+ papers
    const k = v - Nd.offset; if (k < 0 || k >= Nd.tr.length) return "";
    const ys = h.years, cnt = ys.map((_, j) => Nd.n[j][k]), sh = cnt.map((c, j) => 100 * c / Nd.totals[j]), f = Nd.fc[k];
    if (cnt.every(c => c === 0)) return "";
    const t = TRC[Nd.tr[k]] || "", col = t ? TCOLOR[t] : BLUE;
    const w = 350, hh = 214, L = 46, R = 22, Tp = 14, B = 46, n = ys.length;
    const mx = Math.max(...sh, f || 0) * 1.2 || 1, X = j => L + (w - L - R) * j / n, Y = x => Tp + (hh - Tp - B) * (1 - x / mx);
    const st = mx / 4, dg = st < 0.1 ? 3 : st < 1 ? 2 : 1;
    let g = `<svg viewBox="0 0 ${w} ${hh}" style="width:100%;max-width:440px;display:block" role="img" aria-label="Share of ICLR papers per year">`;
    for (let q = 0; q <= 4; q++) { const tv = st * q; g += `<line x1="${L}" x2="${w - R}" y1="${Y(tv)}" y2="${Y(tv)}" stroke="var(--line)" stroke-width="1"/><text x="${L - 6}" y="${Y(tv) + 4}" text-anchor="end" font-size="11" fill="var(--muted)">${tv.toFixed(dg)}</text>`; }
    g += `<path d="M${L},${Tp} V${hh - B} H${w - R}" fill="none" stroke="var(--text)" stroke-width="1.6"/>`;
    g += `<polygon fill="${col}" fill-opacity=".14" points="${X(0)},${hh - B} ${sh.map((x, j) => X(j) + "," + Y(x)).join(" ")} ${X(n - 1)},${hh - B}"/>`;
    g += `<polyline fill="none" stroke="${col}" stroke-width="3" stroke-linejoin="round" points="${sh.map((x, j) => X(j) + "," + Y(x)).join(" ")}"/>`;
    if (f != null) g += `<line x1="${X(n - 1)}" y1="${Y(sh[n - 1])}" x2="${X(n)}" y2="${Y(f)}" stroke="${FCC}" stroke-width="2.6" stroke-dasharray="5 4"/><circle cx="${X(n)}" cy="${Y(f)}" r="6" fill="${FCC}" stroke="#000" stroke-width="1.3"><title>rough guess for ICLR ${ys[n - 1] + 1}: ${f.toFixed(2)}%</title></circle>`;
    sh.forEach((x, j) => { g += `<circle cx="${X(j)}" cy="${Y(x)}" r="6" fill="${YC[j]}" stroke="#000" stroke-width="1.3"><title>ICLR ${ys[j]}: ${x.toFixed(2)}% (${cnt[j]} papers)</title></circle>`; });
    [...ys, (ys[n - 1] + 1) + "*"].forEach((y, j) => { g += `<text x="${X(j)}" y="${hh - B + 18}" text-anchor="middle" font-size="11.5" font-weight="700" fill="${j < n ? YC[j] : FCC}">${y}</text><text x="${X(j)}" y="${hh - B + 34}" text-anchor="middle" font-size="10.5" fill="var(--muted)">${j < n ? "n=" + cnt[j].toLocaleString() : (f != null ? f.toFixed(2) + "%" : "")}</text>`; });
    g += `<text transform="translate(13,${(hh - B + Tp) / 2}) rotate(-90)" text-anchor="middle" font-size="11" font-weight="600" fill="var(--muted)">% of the year's papers</text></svg>`;
    const sl = Nd.sl[k];
    const chips = (t ? `<span class="tpill" style="--tc:${col}">${TNAME[t]}</span>` : "") + (sl != null ? ` <span class="tchip">growth score <b style="color:${col}">${pct(sl)}</b> per year</span>` : "");
    const few = cnt[n - 1] < 20 ? `<div class="pt-hint" style="color:var(--down)">Few papers here, so this curve is noisy. A topic higher up the path gives a steadier trend.</div>` : "";
    return `<div class="sec n" id="trendSec">Five years at ICLR${isP ? " (this paper's topic)" : ""}</div><div class="trendbox">${DATA.id && DATA.id[v] != null ? `<a class="tflow" href="stacked.html#node=${DATA.id[v]}" target="_blank" rel="noopener">See it in the Topic Flow chart &#8599;</a>` : ""}${isP ? `<div class="pt-hint" style="margin-bottom:6px">Topic: <b class="crumb" data-i="${v}" style="cursor:pointer;text-decoration:underline">${esc(DATA.label[v].split(":")[0])}</b></div>` : ""}${chips ? `<div class="tchips">${chips}</div>` : ""}${g}${few}`
      + `<div class="pt-hint" style="margin-top:4px">Share of each year's accepted or rejected ICLR papers that fall in this ${isP ? "paper's topic" : "topic"}. n = papers placed here that year (ICLR 2023 to 2026 placed on this tree, same rule as ROOTS-Shift). Red point = rough damped-trend guess for ${ys[n - 1] + 1}.</div></div>`;
  };

  /* ---------------- stacked area: where ICLR papers went ---------------- */
  const SPAL = [RED, ORANGE, BLUE, GREEN, PURPLE, BROWN];
  function fillOf(j) { const st = Math.floor(j / SPAL.length) % 4; return st === 0 ? SPAL[j % SPAL.length] : `url(#hs${j})`; }
  function patDefs(m) {
    let d = "";
    for (let j = SPAL.length; j < m; j++) { const c = SPAL[j % SPAL.length], st = Math.floor(j / SPAL.length) % 4;
      const mark = st === 1 ? `<path d="M-2,2 l4,-4 M0,8 l8,-8 M6,10 l4,-4" stroke="#000" stroke-width="1.3"/>` : st === 2 ? `<path d="M-2,6 l4,4 M0,0 l8,8 M6,-2 l4,4" stroke="#000" stroke-width="1.3"/>` : `<circle cx="4" cy="4" r="1.5" fill="#000"/>`;
      d += `<pattern id="hs${j}" width="8" height="8" patternUnits="userSpaceOnUse"><rect width="8" height="8" fill="${c}"/>${mark}</pattern>`; }
    return `<defs>${d}</defs>`;
  }
  /* ---------------- Topic Flow: a stacked area you can open, like ROOTS-Shift ---------------- */
  const FL = {v: null, depth: 8, mode: "rel", col: "topic"};
  let KIDS = null;
  function kidsOf() {
    if (KIDS || typeof DATA === "undefined" || !DATA) return KIDS;
    KIDS = DATA.par.map(() => []); DATA.par.forEach((p, i) => { if (p >= 0) KIDS[p].push(i); }); return KIDS;
  }
  function rootOf() { return DATA.par.findIndex(p => p < 0); }
  function levOf(v) { return DATA.lev ? DATA.lev[v] : 0; }
  function frontier(v, target) {                      // split the biggest topic until there are about `target` areas
    const K = kidsOf(), sub = u => K[u].filter(c => levOf(c) >= 1);
    let out = sub(v); if (!out.length) return [v];
    for (let g = 0; g < 64 && out.length < target; g++) {
      let best = -1, bn = -1; out.forEach((u, q) => { const nn = ncount(u)[4]; if (sub(u).length && nn > bn) { bn = nn; best = q; } });
      if (best < 0) break; out.splice(best, 1, ...sub(out[best]));
    }
    return out;
  }
  function ncount(v) { const Nd = HY().nodes, k = v - Nd.offset; return Nd.n.map(a => a[k] || 0); }
  function trendOf(v) { const Nd = HY().nodes; return TRC[Nd.tr[v - Nd.offset]] || "stable"; }
  function shortName(v) { return String(DATA.label[v] || "").split(":")[0]; }
  function flowSVG(v, depth, mode, col, small) {
    const h = HY(), ys = h.years, n = ys.length, Nd = h.nodes, B = frontier(v, depth);
    const C = B.map(ncount), sumY = ys.map((_, j) => C.reduce((s, c) => s + c[j], 0));
    const val = (q, j) => mode === "rel" ? (sumY[j] ? 100 * C[q][j] / sumY[j] : 0) : 100 * C[q][j] / Nd.totals[j];
    const ordr = B.map((_, q) => q).sort((a, b) => val(b, n - 1) - val(a, n - 1));
    const top = mode === "rel" ? 100 : Math.max(...ys.map((_, j) => B.reduce((s, _, q) => s + val(q, j), 0))) * 1.08;
    const sm = small || innerWidth < 640, W = sm ? 400 : 780, H = small ? 230 : sm ? 300 : 380;
    const x0 = sm ? 40 : 54, x1 = W - (sm ? 24 : 22), y0 = 12, y1 = H - 36, X = j => x0 + (x1 - x0) * j / (n - 1), Y = q => y1 - q / top * (y1 - y0);
    let s = patDefs(B.length), base = ys.map(() => 0), labs = "";
    const kz = kidsOf();
    ordr.forEach((q, r) => {
      const lo = base.slice(), hi = base.map((b, j) => b + val(q, j)); base = hi;
      const node = B[q], tr = trendOf(node), canOpen = !small && kz[node].some(c => levOf(c) >= 1);
      const fill = col === "trend" ? TCOLOR[tr] : fillOf(r);
      const pts = hi.map((y, j) => X(j) + "," + Y(y)).concat(lo.map((y, j) => X(j) + "," + Y(y)).reverse()).join(" ");
      const tip = `<b>${esc(shortName(node))}</b><br>` + ys.map((y, j) => `${y}: <b>${val(q, j).toFixed(1)}%</b> (${C[q][j].toLocaleString()} papers)`).join("<br>")
        + `<br>${TNAME[tr]}${Nd.sl[node - Nd.offset] != null ? `, growth score ${pct(Nd.sl[node - Nd.offset])} per year` : ""}<br>${small ? "" : canOpen ? "tap to open it" : "tap to see it on the tree"}`;
      s += `<polygon class="fband" points="${pts}" fill="${fill}" stroke="#000" stroke-width="1" ${small ? "" : canOpen ? `data-flopen="${node}"` : `data-hyopen="${node}"`} data-tip="${tip}" style="cursor:${small ? "default" : "pointer"}"/>`;
      ys.forEach((_, j) => { const th = (hi[j] - lo[j]) / top * 100; if (th >= (small ? 11 : sm ? 9 : 6.5)) { const xx = j === 0 ? X(j) + 18 : j === n - 1 ? X(j) - 18 : X(j);
        labs += `<text x="${xx}" y="${(Y(hi[j]) + Y(lo[j])) / 2 + 4}" text-anchor="middle" font-size="11" font-weight="800" fill="#fff" stroke="#000" stroke-width="2.4" paint-order="stroke" pointer-events="none">${val(q, j).toFixed(mode === "rel" ? 0 : 1)}%</text>`; } });
    });
    for (let q = 0; q <= 4; q++) { const y = top * q / 4; s += `<text x="${x0 - 7}" y="${Y(y) + 4}" text-anchor="end" font-size="11" fill="var(--muted)">${y.toFixed(mode === "rel" || top > 20 ? 0 : 1)}%</text>`; }
    ys.forEach((y, j) => { s += `<text x="${X(j)}" y="${y1 + 19}" text-anchor="middle" font-size="12" font-weight="700" fill="${YC[j]}">${y}</text>`; });
    s += `<rect x="${x0}" y="${y0}" width="${x1 - x0}" height="${y1 - y0}" fill="none" stroke="#000" stroke-width="1.6"/>`;
    const svg = `<svg viewBox="0 0 ${W} ${H}" role="img" aria-label="Stacked area of topics per year">${s}${labs}</svg>`;
    if (small) return svg;
    const leg = ordr.map((q, r) => { const node = B[q], tr = trendOf(node), canOpen = kz[node].some(c => levOf(c) >= 1);
      return `<span class="sleg" ${canOpen ? `data-flopen="${node}"` : `data-hyopen="${node}"`} title="${canOpen ? "Open this area" : "See it on the tree"}"><svg width="14" height="14"><rect x=".5" y=".5" width="13" height="13" rx="2" fill="${col === "trend" ? TCOLOR[tr] : fillOf(r)}" stroke="#000"/></svg>${esc(shortName(node))} <span class="tpill" style="--tc:${TCOLOR[tr]}">${TNAME[tr]}</span></span>`; }).join("");
    return svg + `<div class="slegs">${leg}</div>`;
  }
  function flowRail(v) {
    const path = []; for (let u = v; u >= 0; u = DATA.par[u]) path.unshift(u);
    return `<div class="frail">` + path.map((u, k) => `<button type="button" class="fstop${u === v ? " on" : ""}" data-flgo="${u}">${k === 0 ? "All of ICLR" : esc(shortName(u))}</button>`).join(`<span class="fsep">&#8250;</span>`) + `</div>`;
  }
  function flowCard() {
    if (!HY().nodes || typeof DATA === "undefined" || !DATA) return "";
    if (FL.v == null) FL.v = rootOf();
    const v = FL.v, seg = (attr, cur, opts) => `<div class="hyseg hysx">${opts.map(([val, nm]) => `<button type="button" ${attr}="${val}" class="${String(cur) === String(val) ? "on" : ""}">${nm}</button>`).join("")}</div>`;
    const body = flowRail(v)
      + `<div class="fctl"><span class="flab">Height</span>${seg("data-flmode", FL.mode, [["rel", "Share inside"], ["abs", "Share of ICLR"]])}`
      + `<span class="flab">Areas</span>${seg("data-fldepth", FL.depth, [[4, "About 4"], [8, "About 8"], [16, "About 16"]])}`
      + `<span class="flab">Colour</span>${seg("data-flcol", FL.col, [["topic", "Topic"], ["trend", "Trend"]])}`
      + (v !== rootOf() ? `<button type="button" class="rb" data-hyopen="${v}">Open on the tree</button>` : "") + `<a class="rb" href="stacked.html" target="_blank" rel="noopener">Full Topic Flow page &#8599;</a></div>`
      + flowSVG(v, FL.depth, FL.mode, FL.col, false);
    return `<div class="dgrid one" style="margin-top:14px" id="flowcard">` + card(v === rootOf() ? "Topic flow: where ICLR papers went, 2023 to 2027" : `Topic flow inside: ${esc(shortName(v))}`,
      "Each area is a topic of the ROOTS tree; its height is its share of that year's accepted or rejected papers. Tap an area to open the topics inside it, or use the path above to go back. Green, orange, blue and red in Trend colour = rising, new, stable, declining.", body) + `</div>`;
  }
  /* small sub-topic flow for the topic panel */
  window.ROOTS_SUBFLOW = function (i) {
    const h = HY(); if (!h || !h.nodes || typeof DATA === "undefined" || !DATA || i < h.nodes.offset || levOf(i) < 3) return "";
    const B = frontier(i, 4); if (B.length < 2) return "";
    const ys = h.years.length - 1, C = B.map(ncount), ord = B.map((_, q) => q).sort((a, b) => C[b][ys] - C[a][ys]);
    return `<div class="sec n">How its sub-topics moved, 2023 to 2027</div><div class="trendbox">${flowSVG(i, 4, "rel", "topic", true)}`
      + `<div class="slegs">${ord.map((q, r) => `<span class="sleg"><svg width="14" height="14"><rect x=".5" y=".5" width="13" height="13" rx="2" fill="${fillOf(r)}" stroke="#000"/></svg>${esc(shortName(B[q]))} <span class="tpill" style="--tc:${TCOLOR[trendOf(B[q])]}">${TNAME[trendOf(B[q])]}</span></span>`).join("")}</div>`
      + `<div class="pt-hint" style="margin-top:4px">Share of this topic's papers in each of its sub-topics per year. To open them one by one, use Hype Trend &rsaquo; Topic flow.</div></div>`;
  };
  CONF.hype = function () {
    const h = HY();
    if (!h) return `<div class="note bad">The Hype Trend data is not in this build.</div>`;
    const L = hyLevel(), y = h.years, K = L.slope.length, pen = h.penalty[String(h.main_level)] || {};
    if (HS.focus != null && HS.focus >= K) HS.focus = null;
    const ord = L.slope.map((_, k) => k).filter(k => L.n[k][4] >= 10 || L.size[k] >= 20);
    const up = ord.slice().sort((a, b) => L.slope[b] - L.slope[a]).slice(0, 10), dn = ord.slice().sort((a, b) => L.slope[a] - L.slope[b]).slice(0, 10);
    const cnt = t => L.trend.filter(x => x === t).length;
    const lvBtn = (l, name) => `<button type="button" data-hylv="${l}" class="${HS.lv === String(l) ? "on" : ""}">${name} <span>${h.levels[String(l)].node.length}</span></button>`;
    let s = `<p class="dlead">Which ICLR topics are growing and which are fading? We placed every accepted or rejected paper of <b>ICLR 2023 to 2026</b> on the ICLR 2027 ROOTS tree (no new topics) and followed each topic's share of the conference over five years. <b>Growth score</b> = how fast a topic's share grows per year. Type a topic or your paper title to see its trend.</p>`;
    s += `<div class="hybar"><div class="hyseg">${lvBtn(10, "Broad areas")}${lvBtn(8, "Sub-fields")}${lvBtn(6, "Fine topics")}</div>`
      + `<div class="hysearch"><input id="hyq" type="search" placeholder="Search a topic or your paper title" value="${esc(HS.q)}" autocomplete="off"><div id="hyhits"></div></div></div>`;
    if (HS.missing) s += `<div class="note bad" style="margin-bottom:14px">The paper id ${esc(HS.missing)} is not one of the ICLR 2027 papers in ROOTS. Search for its title instead.</div>`;
    if (HS.focus != null) s += focusCard(h, L, HS.focus);
    const sig = (lo, hi) => (lo > 0 || hi < 0) ? "clear" : "not clear";
    s += `<div class="kpis hykpis">`
      + kpi("Growth vs rating, last year", sg(pen.rho_growth26_27_vs_rating || 0, 2), `growth 2026 to 2027 vs 2027 rating, ${pen.topics || 0} sub-fields. 95% CI ${fx(pen.ci_g_lo, 2)} to ${fx(pen.ci_g_hi, 2)}`, PURPLE)
      + kpi("Growth vs rating, 5 years", sg(pen.rho_slope_vs_rating || 0, 2), `growth score vs 2027 rating. 95% CI ${fx(pen.ci_lo, 2)} to ${fx(pen.ci_hi, 2)} (${sig(pen.ci_lo, pen.ci_hi)})`, BLUE)
      + kpi("Noise baseline", `${fx(pen.noise_g_yearshuffle_lo, 2)} to ${fx(pen.noise_g_yearshuffle_hi, 2)}`, "rho when the years of the papers are shuffled (95% range)", BROWN)
      + kpi("Rising / declining", `${cnt("rising") + cnt("new")} / ${cnt("declining")}`, `of ${K} topics at this level (${cnt("new")} new)`, GREEN) + `</div>`;
    s += `<div class="dgrid">` + card("Growing the fastest", "Topics whose share of ICLR grew the most per year, 2023 to 2027. Tap a row for its full trend.", hyRows(L, up))
      + card("Declining the fastest", "Topics whose share of ICLR shrank the most per year.", hyRows(L, dn)) + `</div>`;
    s += flowCard();
    const rr = HS.sx === "g" ? pen.rho_growth26_27_vs_rating : pen.rho_slope_vs_rating;
    s += `<div class="dgrid one" style="margin-top:14px">` + card(`Do faster-growing topics get lower ratings? (rho = ${sg(rr || 0, 2)} for the ${pen.topics || 0} sub-fields)`,
      `Each dot is a topic at the chosen level. Right = growing faster. Up = higher mean review score at ICLR 2027 (z-scored within the year). Tap a dot to see its trend.`
      + `<div class="hyseg hysx"><button type="button" data-hysx="g" class="${HS.sx === "g" ? "on" : ""}">Growth last year</button><button type="button" data-hysx="slope" class="${HS.sx === "slope" ? "on" : ""}">5-year growth score</button></div>`, hyScatter(h, L)) + `</div>`;
    const w = (h.within || []).find(r => r.level === h.main_level) || {};
    s += `<p class="note" style="margin-top:14px">How it works: each earlier paper goes to the level-1 topic with the highest score 0.5 &times; similarity to the topic sentence + 0.5 &times; similarity to the topic's own 2027 papers (all-mpnet-base-v2), then counts for every topic above it, the same rule as ROOTS-Shift for NeurIPS. ICLR 2027 papers are counted where they sit in the tree. Labels: <b>rising</b> or <b>declining</b> when the 95% bootstrap interval of the slope is above or below zero, <b>new</b> when the topic was under a quarter of its 2027 share in 2023-24. Ratings are z-scored within each year. Inside one sub-field over the years, its share and its mean rating do not move together (median rho ${fx(w.median_rho, 2)}, noise ${fx(w.noise_lo, 2)} to ${fx(w.noise_hi, 2)}), so the link is a difference between topics, not a change inside a topic.</p>`;
    return s;
  };
  function hySearch(v) {
    const box = document.getElementById("hyhits"); if (!box) return; HS.q = v; v = v.trim().toLowerCase();
    if (v.length < 2) { box.innerHTML = ""; box.style.display = "none"; return; }
    const h = HY(), L = hyLevel(), out = [];
    L.label.forEach((n, k) => { if (out.length < 6 && n.toLowerCase().includes(v)) out.push(`<div class="hyhit" data-hyk="${k}"><span class="kind topic">Topic</span>${esc(n)}</div>`); });
    if (typeof DATA !== "undefined" && DATA) {
      if (!HS.low) HS.low = h.paper_topic.map((_, i) => DATA.label[i].toLowerCase());
      let m = 0; for (let i = 0; i < HS.low.length && m < 8; i++) if (HS.low[i].includes(v)) { m++; out.push(`<div class="hyhit" data-hyp="${i}"><span class="kind paper">Paper</span>${esc(DATA.label[i])}</div>`); }
    }
    box.innerHTML = out.length ? out.join("") : `<div class="hyhit none">No topic or paper matches</div>`; box.style.display = "block";
  }
  function paperCol(i) { const h = HY(), c6 = h.paper_topic[i]; return HS.lv === "6" ? c6 : h.up[HS.lv][c6]; }
  function hyFocus(k, paper) { HS.focus = k; HS.paper = paper == null ? null : paper; render(); const f = document.getElementById("hyfocus"); if (f) f.scrollIntoView({block: "start"}); }
  document.addEventListener("click", e => {
    if (!dash.classList.contains("on") || cur.t !== "hype") return;
    const sx = e.target.closest("[data-hysx]"); if (sx) { HS.sx = sx.dataset.hysx; render(); const c = document.querySelector(".hysx"); if (c) c.scrollIntoView({block: "center"}); return; }
    const lb = e.target.closest("[data-hylv]"); if (lb) { const old = HS.lv, k = HS.focus, pp = HS.paper; HS.lv = lb.dataset.hylv;
      if (pp != null) HS.focus = paperCol(pp); else if (k != null) { HS.focus = null; } render(); return; }
    const pk = e.target.closest("[data-hyp]"); if (pk) { const i = +pk.dataset.hyp; hyFocus(paperCol(i), i); return; }
    const tk = e.target.closest("[data-hyk]"); if (tk) { hyFocus(+tk.dataset.hyk, null); return; }
    const fo = e.target.closest("[data-flopen],[data-flgo]"); if (fo) { FL.v = +(fo.dataset.flopen || fo.dataset.flgo); render(); const c = document.getElementById("flowcard"); if (c) c.scrollIntoView({block: "start"}); return; }
    const fm = e.target.closest("[data-flmode],[data-fldepth],[data-flcol]"); if (fm) { if (fm.dataset.flmode) FL.mode = fm.dataset.flmode; if (fm.dataset.fldepth) FL.depth = +fm.dataset.fldepth; if (fm.dataset.flcol) FL.col = fm.dataset.flcol; render(); const c = document.getElementById("flowcard"); if (c) c.scrollIntoView({block: "start"}); return; }
    const op = e.target.closest("[data-hyopen]"); if (op) { if (window.ROOTS_SELECT) { close(); window.ROOTS_SELECT(+op.dataset.hyopen); } return; }
  });
  document.addEventListener("input", e => { if (e.target && e.target.id === "hyq") hySearch(e.target.value); });
  document.addEventListener("keydown", e => { if (e.target && e.target.id === "hyq" && e.key === "Enter") { const f = document.querySelector("#hyhits .hyhit[data-hyk],#hyhits .hyhit[data-hyp]"); if (f) f.click(); } });
  /* deep links: ?paper=<openreview id> selects that paper on the tree (its details, five-year topic trend and subfield scores);
     ?paper=<id>&hype opens the Hype Trend tab on its topic; ?hype or #hype opens the tab; an unknown id shows a note */
  (function () {
    const u = new URLSearchParams(location.search), pid = (u.get("paper") || "").trim();
    if (!pid && !u.has("hype") && location.hash !== "#hype") return;
    let n = 0; const t = setInterval(() => {
      if (window.EXTRA && window.EXTRA.hype && window.CMP && typeof DATA !== "undefined" && DATA) {
        clearInterval(t); HS.lv = String(HY().main_level);
        const i = pid ? (window.CMP.ids || []).indexOf(pid) : -1;
        if (i >= 0) { HS.focus = paperCol(i); HS.paper = i; }
        HS.missing = pid && i < 0 ? pid : null;
        if (i >= 0 && !u.has("hype") && window.ROOTS_SELECT) { window.ROOTS_SELECT(i); return; }   // email link: open the author's paper on the tree
        open("conf", "hype"); const tb = document.querySelector("#dtabs .on"); if (tb) tb.scrollIntoView({inline: "center", block: "nearest"});
      } else if (++n > 600) clearInterval(t);
    }, 100);
  })();
})();
