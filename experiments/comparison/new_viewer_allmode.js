/* ROOTS new viewer: "All runs" mode (?run=all). Three trees side by side, kept in sync.
   Zoom into a tree to see deeper levels (a node is drawn once its branch is wide enough on screen).
   Click a topic: the other trees open the matching topic, and the cards below compare the three runs. */
function START_ALL(R3, SH) {
  "use strict";
  const $ = id => document.getElementById(id);
  const esc = s => String(s == null ? "" : s).replace(/[&<>"']/g, c => ({"&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;"}[c]));
  const f3 = x => (typeof x === "number" && isFinite(x)) ? x.toFixed(3) : "n/a";
  const cut = (s, n) => { s = String(s || ""); return s.length > n ? s.slice(0, n - 1) + "…" : s; };
  const EX = window.EXTRA, NP = SH.leaf_label.length;
  const RAMP9 = ["#c2262f", "#e4572e", "#f3913d", "#f8c55a", "#e6e06b", "#b4d66a", "#74c46b", "#3aa660", "#13804e"];
  const MEAS = [["avg_rating", "Mean rating", false], ["entail_min", "Entailment (both children)", false], ["faithfulness", "Faithfulness", false],
    ["outsider_fit", "Outsider fit (lower is better)", true], ["specificity_gap", "Specificity gap", false], ["withdrawn_rate", "Withdrawn share", true],
    ["var_rating", "Rating disagreement", true], ["log2_papers", "Topic size (log2 papers)", false]];
  document.documentElement.classList.add("allmode");
  let th = "light"; try { th = localStorage.getItem("tc-theme") || "light"; } catch (e) {}
  document.documentElement.dataset.theme = th;
  $("themeBtn").onclick = () => { const t = document.documentElement.dataset.theme === "dark" ? "light" : "dark"; document.documentElement.dataset.theme = t; try { localStorage.setItem("tc-theme", t); } catch (e) {} draw(); };
  $("sub").textContent = "All three runs side by side";
  $("runDot").style.background = "conic-gradient(#1f5fbf 0 33%,#e89a1c 0 66%,#0f6b38 0)";
  $("runNote").innerHTML = `Viewing <b>All runs</b> &middot; baseline, w_sem 0.5 and level-aware, synced`;

  /* ---------- per run: children, in-order leaf ranges, colours ---------- */
  const T = {};
  for (const r of RUN_IDS) {
    const d = R3[r], M = d.par.length, kids = Array.from({length: M}, () => []); let root = 0;
    for (let i = 0; i < M; i++) d.par[i] < 0 ? (root = i) : kids[d.par[i]].push(i);
    const lo = new Float64Array(M), hi = new Float64Array(M); let k = 0;
    const st = [[root, 0]];
    while (st.length) { const [v, s] = st.pop();
      if (!kids[v].length) { lo[v] = hi[v] = k++; continue; }
      if (s === 0) { st.push([v, 1]); for (let j = kids[v].length - 1; j >= 0; j--) st.push([kids[v][j], 0]); }
      else { lo[v] = Math.min(...kids[v].map(c => lo[c])); hi[v] = Math.max(...kids[v].map(c => hi[c])); } }
    T[r] = {d, M, kids, root, lo, hi, view: {a: 0, b: NP}, sel: -1, bins: {}};
  }
  const label = (r, i) => i < NP ? SH.leaf_label[i] : (R3[r].label[i - NP] || "");
  const val = (r, k, i) => { const a = R3[r].sc[k]; const v = a ? a[i] : null; return (typeof v === "number" && isFinite(v)) ? v : null; };
  function bins(r, k) {
    if (T[r].bins[k]) return T[r].bins[k];
    const v = []; const a = R3[r].sc[k] || []; for (let i = NP; i < a.length; i++) if (typeof a[i] === "number" && isFinite(a[i])) v.push(a[i]);
    v.sort((x, y) => x - y); const q = [1, 2, 3, 4, 5, 6, 7, 8].map(j => v[Math.floor(j / 9 * (v.length - 1))]);
    return (T[r].bins[k] = q);
  }
  function color(r, i) {
    const k = S.metric, v = val(r, k, i); if (v === null) return "var(--missing)";
    const q = bins(r, k); let b = 0; while (b < 8 && v > q[b]) b++;
    const rev = (MEAS.find(m => m[0] === k) || [])[2]; return RAMP9[rev ? 8 - b : b];
  }

  /* ---------- layout of the page ---------- */
  const S = {metric: "avg_rating", phone: 0, src: null, node: -1};
  const av = $("allview");
  av.innerHTML = `<div class="avbar">
      <label class="field"><span>Color</span><select id="avm">${MEAS.map(([k, n]) => `<option value="${k}">${esc(n)}</option>`).join("")}</select></label>
      <div class="search avs"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2"><circle cx="11" cy="11" r="7"/><path d="m20 20-3.5-3.5"/></svg><input id="avq" type="search" placeholder="Search a topic or paper (baseline tree)" autocomplete="off"><div id="avhits"></div></div>
      <button class="resetbtn" id="avreset" title="Show the whole trees again"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2"><path d="M3 12a9 9 0 1 0 3-6.7L3 8"/><path d="M3 3v5h5"/></svg>Reset</button>
      <span class="avhint">Scroll or pinch to zoom, drag to move: deeper levels appear as you zoom. Click a topic and the other trees follow.</span></div>
    <div class="avtabs" id="avtabs">${RUN_IDS.map((r, k) => `<button data-k="${k}" class="${k === 0 ? "on" : ""}" style="--rc:${RUN_COL[r]}"><i></i>${esc(RUN_NAME[r])}</button>`).join("")}</div>
    <div class="avgrid">${RUN_IDS.map((r, k) => `<div class="avp${k === 0 ? " on" : ""}" id="avp-${k}" style="--rc:${RUN_COL[r]}">
      <div class="avph"><i></i><b>${esc(RUN_NAME[r])}</b><span class="avst">${esc(EX.status[r])}</span>
        <span class="avz"><button data-z="in" title="Zoom in">+</button><button data-z="out" title="Zoom out">&minus;</button><button data-z="fit" title="Whole tree">&#8634;</button></span></div>
      <div class="avc"><canvas id="avc-${k}"></canvas><div class="avleg" id="avl-${k}"></div></div></div>`).join("")}</div>
    <div class="avinfo" id="avinfo"><div class="avempty">Click a topic in any tree, or search above. The matching topic opens in all three trees and the three runs are compared here.</div></div>`;
  const cvs = RUN_IDS.map((_, k) => $("avc-" + k)), tip = document.body.appendChild(Object.assign(document.createElement("div"), {id: "avtip"}));
  $("avm").onchange = e => { S.metric = e.target.value; draw(); };
  $("avtabs").querySelectorAll("button").forEach(b => b.onclick = () => { S.phone = +b.dataset.k; $("avtabs").querySelectorAll("button").forEach(x => x.classList.toggle("on", x === b));
    av.querySelectorAll(".avp").forEach((p, k) => p.classList.toggle("on", k === S.phone)); resize(); });
  $("avreset").onclick = () => { RUN_IDS.forEach(r => { T[r].view = {a: 0, b: NP}; T[r].sel = -1; }); S.node = -1; S.src = null;
    $("avinfo").innerHTML = `<div class="avempty">Click a topic in any tree, or search above.</div>`; draw(); };

  /* ---------- drawing ---------- */
  let dpr = Math.max(1, Math.min(2, window.devicePixelRatio || 1));
  function resize() { cvs.forEach(c => { const b = c.parentElement.getBoundingClientRect(); c.width = Math.max(10, b.width * dpr); c.height = Math.max(10, b.height * dpr); c.style.width = b.width + "px"; c.style.height = b.height + "px"; }); draw(); }
  const PADX = 14, TOP = 18, BOT = 16, SPAN = 16;
  function geo(k) { const c = cvs[k], w = c.width / dpr, h = c.height / dpr, t = T[RUN_IDS[k]], sc = (w - 2 * PADX) / Math.max(1e-9, t.view.b - t.view.a), lm = t.levMin == null ? 0 : t.levMin;
    return {w, h, X: x => PADX + (x - t.view.a) * sc, Y: lv => TOP + (16 - lv) / Math.max(1, 16 - lm) * (h - TOP - BOT - 14), sc}; }
  function visible(k) {                     // which nodes are wide enough on screen to draw, and the lowest level among them
    const t = T[RUN_IDS[k]], c = cvs[k], w = c.width / dpr, sc = (w - 2 * PADX) / Math.max(1e-9, t.view.b - t.view.a), X = x => PADX + (x - t.view.a) * sc;
    let lm = 16; const st = [t.root];
    while (st.length) { const v = st.pop(); if (X(t.hi[v] + 1) < -20 || X(t.lo[v]) > w + 20) continue; lm = Math.min(lm, t.d.lev[v]);
      if (t.kids[v].length && ((t.hi[v] - t.lo[v] + 1) * sc > SPAN || t.d.lev[v] >= 14)) for (const ch of t.kids[v]) st.push(ch); }
    t.levMin = lm; }
  const cx = (t, v) => (t.lo[v] + t.hi[v] + 1) / 2;
  function drawOne(k) {
    visible(k);
    const r = RUN_IDS[k], t = T[r], c = cvs[k], ctx = c.getContext("2d"), g = geo(k), lev = t.d.lev, css = getComputedStyle(document.documentElement);
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0); ctx.clearRect(0, 0, g.w, g.h);
    const pathSet = new Set(); for (let v = t.sel; v >= 0; v = t.d.par[v]) pathSet.add(v);
    const lineC = css.getPropertyValue("--link").trim() || "rgba(71,85,105,.4)";
    const drawn = []; const st = [t.root];
    while (st.length) {
      const v = st.pop(), x = g.X(cx(t, v)), y = g.Y(lev[v]);
      const spanPx = (t.hi[v] - t.lo[v] + 1) * g.sc;
      if (g.X(t.hi[v] + 1) < -20 || g.X(t.lo[v]) > g.w + 20) continue;
      drawn.push(v);
      if (t.kids[v].length && (spanPx > SPAN || lev[v] >= 14)) for (const ch of t.kids[v]) {
        const x2 = g.X(cx(t, ch)), y2 = g.Y(lev[ch]);
        ctx.beginPath(); ctx.moveTo(x, y); ctx.bezierCurveTo(x, (y + y2) / 2, x2, (y + y2) / 2, x2, y2);
        const on = pathSet.has(ch); ctx.strokeStyle = on ? RUN_COL[r] : lineC; ctx.lineWidth = on ? 3 : 1; ctx.stroke(); st.push(ch); }
    }
    t.hit = [];
    for (const v of drawn) { const x = g.X(cx(t, v)), y = g.Y(lev[v]), rad = v < NP ? 3.2 : Math.max(3.4, Math.min(9, 2 + Math.log2(t.d.np[v] || 2) * 0.55));
      ctx.beginPath(); ctx.arc(x, y, rad, 0, 7); ctx.fillStyle = color(r, v); ctx.fill(); ctx.lineWidth = 1; ctx.strokeStyle = "rgba(0,0,0,.35)"; ctx.stroke();
      t.hit.push([v, x, y, rad]); }
    if (t.sel >= 0) { let v = t.sel; while (v >= 0 && !t.hit.some(h => h[0] === v)) v = t.d.par[v];
      if (v >= 0) { const h = t.hit.find(q => q[0] === v); ctx.beginPath(); ctx.arc(h[1], h[2], h[3] + 6, 0, 7); ctx.lineWidth = 3; ctx.strokeStyle = RUN_COL[r]; ctx.stroke();
        ctx.beginPath(); ctx.arc(h[1], h[2], h[3] + 10, 0, 7); ctx.lineWidth = 1.5; ctx.setLineDash([4, 3]); ctx.stroke(); ctx.setLineDash([]);
        const lab = cut(label(r, t.sel).split(":")[0], 44), tw = ctx.measureText(lab).width; ctx.font = "600 12px Inter, Segoe UI, sans-serif";
        const lx = Math.max(6, Math.min(g.w - ctx.measureText(lab).width - 14, h[1] - ctx.measureText(lab).width / 2)), ly = Math.max(16, h[2] - h[3] - 16);
        ctx.fillStyle = css.getPropertyValue("--halo").trim() || "rgba(255,255,255,.9)"; ctx.fillRect(lx - 5, ly - 12, ctx.measureText(lab).width + 10, 17);
        ctx.fillStyle = css.getPropertyValue("--text").trim() || "#000"; ctx.fillText(lab, lx, ly); void tw; } }
    $("avl-" + k).innerHTML = `${esc((MEAS.find(m => m[0] === S.metric) || [0, S.metric])[1])}: <i style="background:${RAMP9[0]}"></i>${(MEAS.find(m => m[0] === S.metric) || [])[2] ? "high" : "low"} <i style="background:${RAMP9[8]}"></i>${(MEAS.find(m => m[0] === S.metric) || [])[2] ? "low" : "high"}`;
  }
  let raf = 0; function draw() { cancelAnimationFrame(raf); raf = requestAnimationFrame(() => cvs.forEach((_, k) => drawOne(k))); }

  /* ---------- interaction: zoom, pan, click, hover ---------- */
  function zoomAt(k, f, px) { const t = T[RUN_IDS[k]], g = geo(k), x = t.view.a + (px - PADX) / g.sc; let w = (t.view.b - t.view.a) / f; w = Math.max(3, Math.min(NP, w));
    let a = x - (px - PADX) / ((g.w - 2 * PADX) / w); a = Math.max(0, Math.min(NP - w, a)); t.view = {a, b: a + w}; draw(); }
  function focusNode(r, v) { const t = T[r]; if (v < 0) return; const w = Math.max(6, (t.hi[v] - t.lo[v] + 1) * 1.35), m = cx(t, v);
    let a = Math.max(0, Math.min(NP - w, m - w / 2)); t.view = {a, b: a + w}; }
  cvs.forEach((c, k) => {
    const r = RUN_IDS[k]; let drag = null; const ptr = new Map();
    c.addEventListener("wheel", e => { e.preventDefault(); const b = c.getBoundingClientRect(); zoomAt(k, e.deltaY < 0 ? 1.35 : 1 / 1.35, e.clientX - b.left); }, {passive: false});
    c.addEventListener("pointerdown", e => { c.setPointerCapture(e.pointerId); ptr.set(e.pointerId, e.clientX); drag = {x: e.clientX, v: {...T[r].view}, moved: false, d0: null};
      if (ptr.size === 2) { const xs = [...ptr.values()]; drag.d0 = Math.abs(xs[0] - xs[1]); } });
    c.addEventListener("pointermove", e => {
      const b = c.getBoundingClientRect(), mx = e.clientX - b.left, my = e.clientY - b.top;
      if (drag && ptr.has(e.pointerId)) { ptr.set(e.pointerId, e.clientX);
        if (ptr.size === 2 && drag.d0) { const xs = [...ptr.values()], d = Math.abs(xs[0] - xs[1]); if (d > 10) { zoomAt(k, d / drag.d0, (xs[0] + xs[1]) / 2 - b.left); drag.d0 = d; drag.moved = true; } return; }
        const dx = e.clientX - drag.x; if (Math.abs(dx) > 4) drag.moved = true;
        if (drag.moved) { const g = geo(k), w = drag.v.b - drag.v.a; let a = drag.v.a - dx / g.sc; a = Math.max(0, Math.min(NP - w, a)); T[r].view = {a, b: a + w}; draw(); } return; }
      const h = nearest(k, mx, my); if (h) { const v = h[0], s = val(r, S.metric, v);
        tip.innerHTML = `<b>${esc(cut(label(r, v), 110))}</b><br>${v < NP ? "Paper" : "Level " + T[r].d.lev[v] + " · " + (T[r].d.np[v] || 0).toLocaleString() + " papers"}${s === null ? "" : " · " + esc((MEAS.find(m => m[0] === S.metric) || [0, ""])[1]) + " " + f3(s)}`;
        tip.style.opacity = 1; tip.style.left = Math.min(e.clientX + 14, innerWidth - 300) + "px"; tip.style.top = (e.clientY + 12) + "px"; c.style.cursor = "pointer"; }
      else { tip.style.opacity = 0; c.style.cursor = "grab"; } });
    const up = e => { ptr.delete(e.pointerId); if (!drag) return; const b = c.getBoundingClientRect();
      if (!drag.moved && ptr.size === 0) { const h = nearest(k, e.clientX - b.left, e.clientY - b.top); if (h) choose(r, h[0]); }
      if (ptr.size === 0) drag = null; };
    c.addEventListener("pointerup", up); c.addEventListener("pointercancel", up);
    c.addEventListener("pointerleave", () => { tip.style.opacity = 0; });
    c.addEventListener("dblclick", () => { T[r].view = {a: 0, b: NP}; draw(); });
  });
  av.querySelectorAll(".avz button").forEach(b => b.onclick = () => { const k = +b.closest(".avp").id.split("-")[1], g = geo(k);
    if (b.dataset.z === "fit") { T[RUN_IDS[k]].view = {a: 0, b: NP}; draw(); } else zoomAt(k, b.dataset.z === "in" ? 1.8 : 1 / 1.8, g.w / 2); });
  function nearest(k, x, y) { const t = T[RUN_IDS[k]]; let best = null, bd = 1e9; for (const h of t.hit || []) { const d = Math.hypot(h[1] - x, h[2] - y); if (d < Math.max(10, h[3] + 5) && d < bd) { bd = d; best = h; } } return best; }

  /* ---------- selection and sync ---------- */
  function matchFrom(src, v, r) {
    if (v < NP) return {i: v, j: 1, how: "same paper"};
    if (src === r) return {i: v, j: 1, how: "you clicked here"};
    if (EX.md5[src] === EX.md5[r]) return {i: v, j: 1, how: "same tree, same node"};
    const m = EX.maps[src + "|" + r]; if (!m) return null; const to = m.to[v - NP]; return to < 0 ? null : {i: to, j: m.j[v - NP], how: "largest paper overlap at the same level"};
  }
  function choose(src, v) {
    S.src = src; S.node = v; const res = {};
    for (const r of RUN_IDS) { const m = matchFrom(src, v, r); res[r] = m; T[r].sel = m ? m.i : -1; if (m) focusNode(r, m.i); }
    try { history.replaceState(null, "", location.pathname + "?run=all&from=" + src + "#node=" + v); } catch (e) {}
    draw(); info(res);
  }
  window.ROOTS_SELECT = id => choose("baseline", +id);
  function info(res) {
    const isP = S.node < NP, rows = [["avg_rating", "Mean rating", false], ["entail_min", "Entailment", false], ["faithfulness", "Faithfulness", false], ["outsider_fit", "Outsider fit (lower = better)", true], ["withdrawn_rate", "Withdrawn share", true]];
    let h = `<div class="avcards">` + RUN_IDS.map(r => { const m = res[r], t = T[r];
      if (!m) return `<div class="cmpcard" style="--rc:${RUN_COL[r]}"><div class="cmph"><i></i>${esc(RUN_NAME[r])}</div><div class="cmpm">No matching topic at this level.</div></div>`;
      let body = "";
      if (isP) { const path = []; for (let u = t.d.par[m.i]; u >= 0 && path.length < 40; u = t.d.par[u]) path.push(u);
        body = `<div class="cmpt">${esc(cut(label(r, m.i), 160))}</div><div class="cmpm">Its topics in this run (2, 5 and 8 steps up):</div>` + [2, 5, 8].filter(s => s < path.length).map(s => `<div class="cmpp">${esc(cut(label(r, path[s]), 150))}</div>`).join(""); }
      else body = `<div class="cmpm">${m.how}${m.j < 1 ? ` &middot; overlap <b>${(100 * m.j).toFixed(0)}%</b>` : ""} &middot; level <b>${t.d.lev[m.i]}</b> &middot; <b>${(t.d.np[m.i] || 0).toLocaleString()}</b> papers</div><div class="cmpt">${esc(label(r, m.i))}</div>`;
      return `<div class="cmpcard${r === S.src ? " here" : ""}" style="--rc:${RUN_COL[r]}"><div class="cmph"><i></i>${esc(RUN_NAME[r])}${r === S.src ? '<span class="youare">clicked</span>' : ""}</div>${body}
        <a class="rb primary cmpgo2" href="${location.pathname}?run=${r}#node=${m.i}">Open in the full ${esc(RUN_NAME[r])} viewer &#8599;</a></div>`; }).join("") + `</div>`;
    if (!isP) {
      h += `<div class="tblwrap avtbl"><table class="dt" style="min-width:0"><tr><th>Score</th>${RUN_IDS.map(r => `<th style="color:${RUN_COL[r]}">${esc(RUN_NAME[r])}</th>`).join("")}</tr>`
        + rows.map(([k, n, lo]) => { const v = RUN_IDS.map(r => res[r] ? val(r, k, res[r].i) : null), ok = v.filter(x => x !== null);
          const best = ok.length > 1 && Math.max(...ok) !== Math.min(...ok) ? (lo ? Math.min(...ok) : Math.max(...ok)) : null;
          return `<tr><td>${esc(n)}</td>${v.map(x => `<td class="n${x !== null && x === best ? " best" : ""}">${f3(x)}</td>`).join("")}</tr>`; }).join("") + `</table></div>`
        + `<div class="avnote">Green = best of the three. Description scores are from stage s05. When the trees differ, the topics are matched by the largest share of papers at the same level.</div>`;
    }
    $("avinfo").innerHTML = h;
  }

  /* ---------- search (baseline tree; papers are the same in every run) ---------- */
  const q = $("avq"), hits = $("avhits"); let qt = 0;
  q.addEventListener("input", () => { clearTimeout(qt); qt = setTimeout(() => {
    const v = q.value.trim().toLowerCase(); if (!v) { hits.style.display = "none"; return; }
    const out = []; const B = R3.baseline;
    for (let i = 0; i < B.label.length && out.length < 25; i++) if (B.label[i].toLowerCase().includes(v)) out.push(i + NP);
    for (let i = 0; i < NP && out.length < 40; i++) if (SH.leaf_label[i].toLowerCase().includes(v)) out.push(i);
    hits.innerHTML = out.length ? out.map(i => `<div class="hit" data-i="${i}"><span class="kind ${i < NP ? "paper" : "topic"}">${i < NP ? "Paper" : "Topic"}</span><span class="t">${esc(cut(label("baseline", i), 120))}</span><span class="sc">${f3(val("baseline", "avg_rating", i))}</span></div>`).join("") : `<div class="hits-empty">No match</div>`;
    hits.style.display = "block"; }, 120); });
  hits.addEventListener("mousedown", e => { const h = e.target.closest(".hit"); if (!h) return; e.preventDefault(); hits.style.display = "none"; q.blur(); choose("baseline", +h.dataset.i); });
  document.addEventListener("mousedown", e => { if (!e.target.closest(".avs")) hits.style.display = "none"; });

  /* ---------- run switcher ---------- */
  const rs = $("runSel");
  rs.innerHTML = RUN_IDS.map(r => `<option value="${r}">${esc(({"baseline": "Baseline", "w_sem_0.5": "w_sem 0.5", "level_aware": "Level-aware"})[r])}</option>`).join("") + `<option value="all">All runs</option>`;
  rs.value = "all";
  rs.onchange = () => { const r = rs.value; let node = -1; if (S.node >= 0 && S.src) { const m = matchFrom(S.src, S.node, r); node = m ? m.i : -1; }
    try { localStorage.setItem("roots-run", r); } catch (e) {} location.href = location.pathname + "?run=" + r + (node >= 0 ? "#node=" + node : ""); };

  window.addEventListener("resize", () => { dpr = Math.max(1, Math.min(2, window.devicePixelRatio || 1)); resize(); });
  resize();
  const L = $("loading"); if (L) { L.style.opacity = 0; setTimeout(() => L.remove(), 400); }
  const m = location.hash.match(/node=(\d+)/), from = new URLSearchParams(location.search).get("from");
  if (m) choose(RUN_IDS.includes(from) ? from : "baseline", +m[1]);
}
