"""Interactive news-vs-novels scatter: one point per construction or lexical type.

figure_html(...) returns a <figure> with its data inline as JSON; ASSETS renders every such figure.
Plain SVG and vanilla JS, no libraries.
"""
import csv
import json
from pathlib import Path

GLOSS = json.load(open(Path(__file__).with_name('erg-glosses.json')))
MODELS = ['claude_sonnet_5_5', 'gemini_3_1_pro', 'gpt_6_sol', 'mistral_large_4']
SHAPE = {'claude_sonnet_5_5': 'circle', 'gemini_3_1_pro': 'square', 'gpt_6_sol': 'diamond', 'mistral_large_4': 'triangle'}


def spec(tsv, sources, kind):
    pts = []
    for r in csv.DictReader(open(tsv), delimiter='\t'):
        g = GLOSS.get(r['type'], {})
        pts.append({'k': r['type'], 'g': g.get('d', ''), 'ex': g.get('ex', ''),
                    'x': float(r['news_log2_llm_vs_human']), 'y': float(r['literary_log2_llm_vs_human']),
                    'nh': 100 * float(r['news_human_share']), 'nl': 100 * float(r['news_llm_share']),
                    'lh': 100 * float(r['literary_human_share']), 'll': 100 * float(r['literary_llm_share']),
                    'm': {m: float(r[f'literary_log2_{m}']) for m in MODELS}})
    return {'kind': kind, 'pts': pts,
            'models': [{'id': m, 'label': sources[m]['label'], 'color': sources[m]['color'], 'shape': SHAPE[m]}
                       for m in MODELS]}


def figure_html(fid, caption, sp):
    data = json.dumps(sp, ensure_ascii=False).replace('</', '<\\/')
    return f'''<figure id="{fid}" class="scfig">
  <figcaption><p>{caption}</p></figcaption>
  <div class="sc"><noscript>This chart needs JavaScript.</noscript></div>
  <script type="application/json" class="scdata">{data}</script>
</figure>'''


ASSETS = r'''<style>
/* News-vs-novels scatter: hover names a point, click pins it and shows the four novel models, drag zooms. */
.sc { background: var(--surface); border: 1px solid var(--rule); border-radius: 6px; padding: 12px; display: grid; gap: 10px; position: relative; min-width: 0; }
.sc-bar { display: flex; flex-wrap: wrap; gap: 8px 12px; align-items: center; }
.sc-bar input { font: inherit; font-size: 13.5px; padding: 5px 9px; border: 1px solid var(--rule); border-radius: 6px; background: var(--surface); color: var(--fg); min-width: 0; width: 240px; max-width: 100%; }
.sc-bar button { font: inherit; font-size: 13px; padding: 5px 10px; border: 1px solid var(--rule); border-radius: 6px; background: var(--surface); color: var(--fg); cursor: pointer; }
.sc-bar button[disabled] { opacity: .45; cursor: default; }
.sc-bar input:focus-visible, .sc-bar button:focus-visible { outline: 2px solid var(--accent, #2a78d6); outline-offset: 1px; }
.sc-hint { font-size: 12px; color: var(--muted); margin: 0; max-width: none; }
.sc svg { display: block; width: 100%; height: auto; touch-action: none; user-select: none; }
.sc svg text { fill: var(--fg); font-family: var(--body); }
.sc .tick { font-size: 11px; fill: var(--muted) !important; }
.sc .axl { font-size: 12px; fill: var(--muted) !important; }
.sc .grid { stroke: var(--rule); }
.sc .axis0 { stroke: var(--muted); stroke-width: 1; }
.sc .quad { fill: var(--accent, #2a78d6); fill-opacity: .07; }
.sc .pt { fill: var(--accent, #2a78d6); stroke: var(--surface); stroke-width: 1; cursor: pointer; }
.sc .pt.dim { fill-opacity: .25; }
.sc .pt.on { fill: var(--fg); }
.sc .plab { font-size: 11px; font-family: ui-monospace, SFMono-Regular, Menlo, monospace; paint-order: stroke; stroke: var(--surface); stroke-width: 3px; pointer-events: none; }
.sc .brush { fill: var(--accent, #2a78d6); fill-opacity: .1; stroke: var(--accent, #2a78d6); stroke-dasharray: 3 2; }
.sc-panel { border-top: 1px solid var(--rule); padding-top: 10px; display: grid; gap: 6px; font-size: 13.5px; }
.sc-panel[hidden] { display: none; }
.sc-panel code { font-size: 13px; }
.sc-panel .gl { color: var(--muted); }
.sc-panel table { width: auto; font-size: 13px; }
.sc-panel td, .sc-panel th { padding: 3px 12px 3px 0; border: 0; white-space: nowrap; }
.sc-tip { position: absolute; pointer-events: none; z-index: 5; background: var(--fg); color: var(--surface); font-size: 12.5px; line-height: 1.4; padding: 7px 9px; border-radius: 5px; max-width: 290px; box-shadow: 0 2px 8px rgba(0,0,0,.18); }
.sc-tip code { color: inherit; font-size: 12px; }
</style>
<script>
(function () {
  const NS = 'http://www.w3.org/2000/svg';
  const el = (t, a, p) => { const n = document.createElementNS(NS, t); for (const k in a) n.setAttribute(k, a[k]); if (p) p.appendChild(n); return n; };
  const f2 = x => (x >= 0 ? '+' : '−') + Math.abs(x).toFixed(2);
  const times = x => { const r = Math.pow(2, x); return r >= 1 ? r.toFixed(2) + '× as often as' : (1 / r).toFixed(2) + '× less often than'; };
  function shape(g, kind, x, y, r, color) {
    let n;
    if (kind === 'circle') n = el('circle', { cx: x, cy: y, r: r }, g);
    else if (kind === 'square') n = el('rect', { x: x - r * .88, y: y - r * .88, width: r * 1.76, height: r * 1.76 }, g);
    else if (kind === 'diamond') n = el('path', { d: `M${x},${y - r * 1.25}L${x + r * 1.25},${y}L${x},${y + r * 1.25}L${x - r * 1.25},${y}Z` }, g);
    else n = el('path', { d: `M${x},${y - r * 1.2}L${x + r * 1.15},${y + r * .85}L${x - r * 1.15},${y + r * .85}Z` }, g);
    n.setAttribute('fill', color); n.setAttribute('stroke', 'var(--surface)'); n.setAttribute('stroke-width', '1'); return n;
  }
  function ticks(lo, hi, n) {
    const span = hi - lo, m = Math.pow(10, Math.floor(Math.log10(span / n)));
    const step = [1, 2, 2.5, 5, 10].map(k => k * m).find(s => span / s <= n) || 10 * m;
    const out = []; for (let v = Math.ceil(lo / step) * step; v <= hi + 1e-9; v += step) out.push(+v.toFixed(10)); return out;
  }
  function init(box) {
    const sp = JSON.parse(box.parentNode.querySelector('.scdata').textContent), P = sp.pts, M = sp.models;
    const noun = sp.kind === 'constr' ? 'construction' : 'lexical type';
    const span = vs => { const lo = Math.min(0, ...vs), hi = Math.max(0, ...vs), pad = (hi - lo) * .06; return [lo - pad, hi + pad]; };
    const full = [...span(P.map(p => p.x)), ...span(P.map(p => p.y))];
    const st = { dom: full.slice(), pin: null };
    box.innerHTML = '';
    const bar = document.createElement('div'); bar.className = 'sc-bar'; box.appendChild(bar);
    const inp = document.createElement('input'); inp.type = 'search'; inp.placeholder = `Find a ${noun}…`; inp.setAttribute('aria-label', `Find a ${noun} by name`);
    const dl = document.createElement('datalist'); dl.id = 'dl-' + Math.random().toString(36).slice(2); P.forEach(p => { const o = document.createElement('option'); o.value = p.k; dl.appendChild(o); });
    inp.setAttribute('list', dl.id); bar.appendChild(inp); bar.appendChild(dl);
    inp.addEventListener('change', () => { const p = P.find(q => q.k === inp.value.trim()); if (p) { st.pin = p; draw(); } });
    const reset = document.createElement('button'); reset.type = 'button'; reset.textContent = 'Reset zoom'; reset.onclick = () => { st.dom = full.slice(); draw(); }; bar.appendChild(reset);
    const hint = document.createElement('p'); hint.className = 'sc-hint';
    hint.textContent = `Hover a point for its name; click it to see the four novel models; drag a rectangle to zoom in.`; box.appendChild(hint);
    const wrap = document.createElement('div'); box.appendChild(wrap);
    const panel = document.createElement('div'); panel.className = 'sc-panel'; panel.hidden = true; panel.setAttribute('aria-live', 'polite'); box.appendChild(panel);
    const tip = document.createElement('div'); tip.className = 'sc-tip'; tip.hidden = true; box.appendChild(tip);
    function showTip(ev, p) {
      tip.innerHTML = `<code>${p.k}</code>` + (p.g ? `<br><i>${p.g}</i>` : '') + (p.ex ? `<br>e.g. “${p.ex}”` : '') +
        `<br>news: ${f2(p.x)} (LLMs use it ${times(p.x)} NYT)<br>novels: ${f2(p.y)} (LLMs use it ${times(p.y)} the authors)`;
      tip.hidden = false;
      const bb = box.getBoundingClientRect(); let x = ev.clientX - bb.left + 14, y = ev.clientY - bb.top + 14;
      if (x + tip.offsetWidth > bb.width - 4) x = ev.clientX - bb.left - tip.offsetWidth - 14;
      if (y + tip.offsetHeight > bb.height - 4) y = ev.clientY - bb.top - tip.offsetHeight - 14;
      tip.style.left = Math.max(4, x) + 'px'; tip.style.top = Math.max(4, y) + 'px';
    }
    function fillPanel(p) {
      if (!p) { panel.hidden = true; return; }
      const rows = M.map(m => `<tr><td><svg width="12" height="12" viewBox="0 0 12 12" aria-hidden="true">${''}</svg> ${m.label}</td><td class="n">${f2(p.m[m.id])}</td><td>${times(p.m[m.id])} the human authors</td></tr>`).join('');
      panel.innerHTML = `<div><code>${p.k}</code> ${p.g ? `<span class="gl">— ${p.g}${p.ex ? `, e.g. “${p.ex}”` : ''}</span>` : ''}</div>
        <table><tbody>
        <tr><td>News: 2025 LLMs vs NYT</td><td class="n">${f2(p.x)}</td><td>share ${p.nl.toFixed(3)}% vs ${p.nh.toFixed(3)}%</td></tr>
        <tr><td>Novels: mean of the four models</td><td class="n">${f2(p.y)}</td><td>share ${p.ll.toFixed(3)}% vs ${p.lh.toFixed(3)}%</td></tr>
        ${rows}</tbody></table>
        <p class="sc-hint">log₂ ratios (0 = as often as the human texts). In the chart, the four models appear as colored marks at this ${noun}’s news value. Click the point again or press Escape to clear.</p>`;
      panel.querySelectorAll('tbody tr').forEach((tr, i) => { if (i < 2) return; const m = M[i - 2]; const sv = tr.querySelector('svg'); shape(sv, m.shape, 6, 6, 4.2, m.color); });
      panel.hidden = false;
    }
    function draw() {
      const W = Math.max(300, wrap.clientWidth || 600), H = Math.round(Math.min(W * .82, 640));
      const L = 46, R = W - 10, T = 10, B = H - 42;
      let [x0, x1, y0, y1] = st.dom;
      if (st.pin && st.dom.every((v, i) => v === full[i])) {   // unzoomed: make room for the pinned type's four models
        const ys = Object.values(st.pin.m), pad = (y1 - y0) * .04;
        y0 = Math.min(y0, Math.min(...ys) - pad); y1 = Math.max(y1, Math.max(...ys) + pad);
      }
      const sx = v => L + (v - x0) / (x1 - x0) * (R - L), sy = v => B - (v - y0) / (y1 - y0) * (B - T);
      wrap.innerHTML = '';
      const svg = el('svg', { viewBox: `0 0 ${W} ${H}`, role: 'img', 'aria-label': `Each point is a ${noun}: LLM-vs-human log2 ratio in news (horizontal) and in the novels (vertical).` }, wrap);
      const clip = el('clipPath', { id: 'c' + box.dataset.uid }, el('defs', {}, svg)); el('rect', { x: L, y: T, width: R - L, height: B - T }, clip);
      const plot = el('g', { 'clip-path': `url(#c${box.dataset.uid})` }, svg);
      el('rect', { x: sx(0), y: T, width: Math.max(0, R - sx(0)), height: Math.max(0, sy(0) - T), class: 'quad' }, plot);
      el('rect', { x: L, y: sy(0), width: Math.max(0, sx(0) - L), height: Math.max(0, B - sy(0)), class: 'quad' }, plot);
      const tx = ticks(x0, x1, Math.max(3, Math.floor((R - L) / 70))), ty = ticks(y0, y1, Math.max(3, Math.floor((B - T) / 50)));
      tx.forEach(t => { el('line', { x1: sx(t), x2: sx(t), y1: T, y2: B, class: 'grid' }, plot); const n = el('text', { x: sx(t), y: B + 15, 'text-anchor': 'middle', class: 'tick' }, svg); n.textContent = (t > 0 ? '+' : '') + t; });
      ty.forEach(t => { el('line', { x1: L, x2: R, y1: sy(t), y2: sy(t), class: 'grid' }, plot); const n = el('text', { x: L - 6, y: sy(t) + 4, 'text-anchor': 'end', class: 'tick' }, svg); n.textContent = (t > 0 ? '+' : '') + t; });
      el('line', { x1: sx(0), x2: sx(0), y1: T, y2: B, class: 'axis0' }, plot); el('line', { x1: L, x2: R, y1: sy(0), y2: sy(0), class: 'axis0' }, plot);
      const xl = el('text', { x: (L + R) / 2, y: H - 6, 'text-anchor': 'middle', class: 'axl' }, svg); xl.textContent = 'news: log₂(2025 LLMs ÷ NYT 2025 human)  →  LLMs use it more';
      const yl = el('text', { x: 12, y: (T + B) / 2, 'text-anchor': 'middle', class: 'axl', transform: `rotate(-90 12 ${(T + B) / 2})` }, svg); yl.textContent = 'novels: log₂(LLMs ÷ human authors)';
      const zoomed = st.dom.some((v, i) => v !== full[i]); reset.disabled = !zoomed;
      // labels: the most extreme points in view (more when zoomed), skipping ones that would collide
      const inView = P.filter(p => p.x >= x0 && p.x <= x1 && p.y >= y0 && p.y <= y1);
      const nLab = zoomed ? 30 : 12, placed = [];
      const cand = inView.slice().sort((a, b) => (Math.abs(b.x) + Math.abs(b.y)) - (Math.abs(a.x) + Math.abs(a.y))).slice(0, nLab);
      P.forEach(p => {
        const c = el('circle', { cx: sx(p.x), cy: sy(p.y), r: st.pin === p ? 6 : 4.5, class: 'pt' + (st.pin && st.pin !== p ? ' dim' : '') + (st.pin === p ? ' on' : '') }, plot);
        c.addEventListener('mousemove', ev => showTip(ev, p)); c.addEventListener('mouseleave', () => tip.hidden = true);
        c.addEventListener('pointerdown', ev => ev.stopPropagation());
        c.addEventListener('click', () => { st.pin = st.pin === p ? null : p; tip.hidden = true; draw(); });
      });
      cand.concat(st.pin && !cand.includes(st.pin) ? [st.pin] : []).forEach(p => {
        const w = p.k.length * 6.6, x = sx(p.x) + 7, y = sy(p.y) - 6;
        const box_ = [x, y - 10, x + w, y + 2];
        if (p !== st.pin && placed.some(b => !(box_[2] < b[0] || box_[0] > b[2] || box_[3] < b[1] || box_[1] > b[3]))) return;
        placed.push(box_);
        const n = el('text', { x: x + w > R ? sx(p.x) - 7 : x, y: y, 'text-anchor': x + w > R ? 'end' : 'start', class: 'plab' }, plot); n.textContent = p.k;
      });
      if (st.pin) {      // the four novel models, drawn at the pinned type's news value
        const p = st.pin, X = sx(p.x), ys = M.map(m => sy(p.m[m.id]));
        el('line', { x1: X, x2: X, y1: Math.min(...ys, sy(p.y)), y2: Math.max(...ys, sy(p.y)), stroke: 'var(--fg)', 'stroke-width': 1, 'stroke-dasharray': '2 2' }, plot);
        M.forEach((m, i) => shape(plot, m.shape, X, ys[i], 5, m.color));
      }
      fillPanel(st.pin);
      // drag to zoom
      let start = null, rect = null;
      const pos = ev => { const b = svg.getBoundingClientRect(); return [(ev.clientX - b.left) * W / b.width, (ev.clientY - b.top) * H / b.height]; };
      svg.addEventListener('pointerdown', ev => { const [x, y] = pos(ev); if (x < L || x > R || y < T || y > B) return; start = [x, y]; rect = el('rect', { x, y, width: 0, height: 0, class: 'brush' }, svg); svg.setPointerCapture(ev.pointerId); });
      svg.addEventListener('pointermove', ev => { if (!start) return; const [x, y] = pos(ev); rect.setAttribute('x', Math.min(x, start[0])); rect.setAttribute('y', Math.min(y, start[1])); rect.setAttribute('width', Math.abs(x - start[0])); rect.setAttribute('height', Math.abs(y - start[1])); });
      svg.addEventListener('pointerup', ev => {
        if (!start) return; const [x, y] = pos(ev), s = start; start = null;
        if (Math.abs(x - s[0]) < 12 || Math.abs(y - s[1]) < 12) { rect.remove(); return; }
        const ix = v => x0 + (v - L) / (R - L) * (x1 - x0), iy = v => y0 + (B - v) / (B - T) * (y1 - y0);
        st.dom = [ix(Math.min(x, s[0])), ix(Math.max(x, s[0])), iy(Math.max(y, s[1])), iy(Math.min(y, s[1]))]; draw();
      });
      svg.addEventListener('dblclick', () => { st.dom = full.slice(); draw(); });
    }
    box.addEventListener('keydown', ev => { if (ev.key === 'Escape' && st.pin) { st.pin = null; draw(); } });
    draw();
    let last = 0; new ResizeObserver(() => { const w = wrap.clientWidth; if (Math.abs(w - last) > 4) { last = w; draw(); } }).observe(wrap);
  }
  const go = () => document.querySelectorAll('.sc').forEach((b, i) => { b.dataset.uid = 'sc' + i; init(b); });
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', go); else go();
})();
</script>'''
