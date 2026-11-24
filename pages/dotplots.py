"""Interactive dot plots (word classes; constructions and lexical types on which the sources differ most).

figure_html(...) returns a <figure> with the chart's data inline as JSON; ASSETS is the CSS + JS that
renders every such figure on the page. Plain SVG and vanilla JS, no libraries.
"""
import csv
import html
import json
from pathlib import Path

GLOSS = json.load(open(Path(__file__).with_name('erg-glosses.json')))
ORDER = ['human', 'claude_sonnet_5_5', 'gemini_3_1_pro', 'gpt_6_sol', 'mistral_large_4']
SHAPE = {'human': 'star', 'claude_sonnet_5_5': 'circle', 'gemini_3_1_pro': 'square', 'gpt_6_sol': 'diamond',
         'mistral_large_4': 'triangle'}


def _sources(sources):
    return [{'id': c, 'label': sources[c]['label'], 'color': sources[c]['color'], 'shape': SHAPE[c]} for c in ORDER]


def word_class_spec(tsv, sources):
    rows = []
    for r in csv.DictReader(open(tsv), delimiter='\t'):
        rows.append({'k': r['class'], 'label': r['class'], 'v': {c: [float(r[c])] for c in ORDER}})
    rows.sort(key=lambda r: -sum(v[0] for v in r['v'].values()))
    return {'mode': 'share', 'unit': '% of all words', 'code': False, 'rows': rows, 'sources': _sources(sources), 'top': len(rows)}


def _is_punct(t):
    t = t.lower()
    return t.startswith('pt') or ('pct' in t) or t.endswith('plr')    # same rule as plot_distributions.py


def top_spec(counts_jsonl, sources, phen='constr', top=25, upto=80):
    """Shares of the most frequent types (punctuation excluded), ranked by the sum of the five sources' shares."""
    from collections import Counter, defaultdict
    freq = defaultdict(Counter)
    for line in open(counts_jsonl):
        r = json.loads(line)
        freq[r['corpus']].update({t: n for t, n in r[phen].items() if not _is_punct(t)})
    share = {c: {t: 100 * n / sum(freq[c].values()) for t, n in freq[c].items()} for c in ORDER}
    pooled = Counter()
    for c in ORDER:
        pooled.update(share[c])
    rows = []
    for t, _ in pooled.most_common(upto):
        g = GLOSS.get(t, {})
        rows.append({'k': t, 'label': t, 'gloss': g.get('d', ''), 'ex': g.get('ex', ''),
                     'v': {c: [share[c].get(t, 0.0)] for c in ORDER}})
    return {'mode': 'share', 'unit': '% of all constructions', 'code': True, 'rows': rows,
            'sources': _sources(sources), 'top': top}


def distinctive_spec(tsv, sources, top=25):
    rows = []
    for r in csv.DictReader(open(tsv), delimiter='\t'):
        g = GLOSS.get(r['type'], {})
        rows.append({'k': r['type'], 'label': r['type'], 'gloss': g.get('d', ''), 'ex': g.get('ex', ''),
                     'v': {c: [float(r[f'{c}_log2ratio']), float(r[f'{c}_lo']), float(r[f'{c}_hi']),
                               100 * float(r[f'{c}_share'])] for c in ORDER}})
    return {'mode': 'log2', 'unit': 'log₂ ratio', 'code': True, 'rows': rows, 'sources': _sources(sources), 'top': top}


def figure_html(fid, title, caption, spec):
    data = json.dumps(spec, ensure_ascii=False).replace('</', '<\\/')
    return f'''<figure id="{fid}" class="dpfig">
  <figcaption><h3>{title}</h3><p>{caption}</p></figcaption>
  <div class="dp" data-for="{fid}"><noscript>This chart needs JavaScript.</noscript></div>
  <script type="application/json" class="dpdata">{data}</script>
</figure>'''


ASSETS = r'''<style>
/* Interactive dot plots: one row per category, the five sources always in the same slot order within a row. */
.dp { background: var(--surface); border: 1px solid var(--rule); border-radius: 6px; padding: 12px 12px 8px; display: grid; gap: 10px; min-width: 0; position: relative; }
.dp-bar { display: flex; flex-wrap: wrap; gap: 8px 16px; align-items: center; justify-content: space-between; }
.dp-key { display: flex; flex-wrap: wrap; gap: 4px 14px; font-size: 13px; margin: 0; padding: 0; list-style: none; }
.dp-key li { display: inline-flex; align-items: center; gap: 6px; white-space: nowrap; }
.dp-ctl { display: inline-flex; border: 1px solid var(--rule); border-radius: 6px; overflow: hidden; font-size: 12.5px; }
.dp-ctl button { font: inherit; background: var(--surface); color: var(--fg); border: 0; padding: 5px 10px; cursor: pointer; }
.dp-ctl button + button { border-left: 1px solid var(--rule); }
.dp-ctl button[aria-pressed="true"] { background: var(--fg); color: var(--surface); }
.dp-ctl button:focus-visible, .dp-more:focus-visible { outline: 2px solid var(--accent, #2a78d6); outline-offset: 1px; }
.dp-hint { font-size: 12px; color: var(--muted); margin: 0; max-width: none; }
.dp svg { display: block; width: 100%; height: auto; overflow: visible; }
.dp svg text { fill: var(--fg); font-family: var(--body); }
.dp .lab { font-size: 12px; font-family: ui-monospace, SFMono-Regular, Menlo, monospace; }
.dp .lab.plain { font-family: var(--body); font-size: 13px; }
.dp .tick { font-size: 11px; fill: var(--muted) !important; }
.dp .grid { stroke: var(--rule); stroke-width: 1; }
.dp .zero { stroke: var(--muted); stroke-width: 1; stroke-dasharray: 3 3; }
.dp .row { cursor: pointer; }
.dp .row:focus { outline: none; }
.dp .row:focus-visible .stripe { stroke: var(--accent, #2a78d6); stroke-width: 2; }
.dp .stripe { fill: transparent; }
.dp .row:nth-of-type(even) .stripe { fill: var(--bg); }
.dp .row:hover .stripe, .dp .row.open .stripe { fill: var(--track, rgba(127,127,127,.12)); }
.dp .gl { font-size: 12px; fill: var(--muted) !important; }
.dp .dl { font-size: 12px; }
.dp-more { justify-self: start; font: inherit; font-size: 13px; background: none; border: 1px solid var(--rule); border-radius: 6px; padding: 5px 10px; color: var(--fg); cursor: pointer; }
.dp-tip { position: absolute; pointer-events: none; z-index: 5; background: var(--fg); color: var(--surface); font-size: 12.5px; line-height: 1.4; padding: 7px 9px; border-radius: 5px; max-width: 280px; box-shadow: 0 2px 8px rgba(0,0,0,.18); }
.dp-tip b { font-weight: 600; }
.dp-tip code { font-size: 12px; color: inherit; }
.dp details { font-size: 13px; }
.dp details summary { cursor: pointer; color: var(--muted); padding: 2px 0; font-weight: 500; }
.dp details .tw { margin-top: 6px; max-height: 420px; overflow: auto; }
</style>
<script>
(function () {
  const NS = 'http://www.w3.org/2000/svg';
  const SLOT = 11, PADY = 7, OPEN_SLOT = 24;
  const el = (tag, attrs, parent) => { const n = document.createElementNS(NS, tag); for (const k in attrs) n.setAttribute(k, attrs[k]); if (parent) parent.appendChild(n); return n; };
  const fmt = (x, d) => (x >= 0 ? '+' : '−') + Math.abs(x).toFixed(d);
  function shape(g, kind, x, y, r, color) {
    let n;
    if (kind === 'circle') n = el('circle', { cx: x, cy: y, r: r }, g);
    else if (kind === 'square') n = el('rect', { x: x - r * 0.88, y: y - r * 0.88, width: r * 1.76, height: r * 1.76, rx: 1 }, g);
    else if (kind === 'diamond') n = el('path', { d: `M${x},${y - r * 1.25}L${x + r * 1.25},${y}L${x},${y + r * 1.25}L${x - r * 1.25},${y}Z` }, g);
    else if (kind === 'triangle') n = el('path', { d: `M${x},${y - r * 1.2}L${x + r * 1.15},${y + r * 0.85}L${x - r * 1.15},${y + r * 0.85}Z` }, g);
    else { let p = ''; for (let i = 0; i < 10; i++) { const a = Math.PI / 2 + i * Math.PI / 5, rr = i % 2 ? r * 0.55 : r * 1.35; p += (i ? 'L' : 'M') + (x + rr * Math.cos(a)).toFixed(1) + ',' + (y - rr * Math.sin(a)).toFixed(1); } n = el('path', { d: p + 'Z' }, g); }
    n.setAttribute('fill', color); n.setAttribute('stroke', 'var(--surface)'); n.setAttribute('stroke-width', '1');
    return n;
  }
  function ticks(lo, hi, n) {
    const span = hi - lo, step0 = span / n, mag = Math.pow(10, Math.floor(Math.log10(step0)));
    const step = [1, 2, 2.5, 5, 10].map(m => m * mag).find(s => span / s <= n) || 10 * mag;
    const out = []; for (let v = Math.ceil(lo / step) * step; v <= hi + 1e-9; v += step) out.push(+v.toFixed(10));
    return out;
  }
  function init(box) {
    const spec = JSON.parse(box.parentNode.querySelector('.dpdata').textContent);
    const S = spec.sources, LOG = spec.mode === 'log2', CODE = spec.code !== false && (LOG || spec.code);
    const st = { rel: 'mean', all: false, open: null };
    box.innerHTML = '';
    const bar = document.createElement('div'); bar.className = 'dp-bar'; box.appendChild(bar);
    const key = document.createElement('ul'); key.className = 'dp-key'; key.setAttribute('aria-label', 'Sources, in their order within each row (top to bottom)'); bar.appendChild(key);
    S.forEach(s => { const li = document.createElement('li'); const sv = el('svg', { width: 14, height: 14, viewBox: '0 0 14 14', 'aria-hidden': 'true' }); shape(sv, s.shape, 7, 7, 5, s.color); li.appendChild(sv); li.appendChild(document.createTextNode(s.label)); key.appendChild(li); });
    const ctl = document.createElement('div'); ctl.className = 'dp-ctl'; ctl.setAttribute('role', 'group');
    ctl.setAttribute('aria-label', 'What the horizontal position shows');
    const opts = LOG ? [['mean', 'Relative to the mean of the sources'], ['human', 'Relative to the human authors']]
                     : [['mean', 'Share of words'], ['human', 'Difference from the human authors']];
    opts.forEach(([v, t]) => { const b = document.createElement('button'); b.type = 'button'; b.textContent = t; b.dataset.v = v; b.onclick = () => { st.rel = v; draw(); }; ctl.appendChild(b); });
    bar.appendChild(ctl);
    const hint = document.createElement('p'); hint.className = 'dp-hint'; box.appendChild(hint);
    const svgWrap = document.createElement('div'); box.appendChild(svgWrap);
    const tip = document.createElement('div'); tip.className = 'dp-tip'; tip.hidden = true; box.appendChild(tip);
    let more = null;
    if (spec.rows.length > spec.top) {
      more = document.createElement('button'); more.type = 'button'; more.className = 'dp-more';
      more.onclick = () => { st.all = !st.all; draw(); }; box.appendChild(more);
    }
    // numbers table
    const det = document.createElement('details'); const sm = document.createElement('summary');
    sm.textContent = 'Show the numbers'; det.appendChild(sm); const tw = document.createElement('div'); tw.className = 'tw'; det.appendChild(tw); box.appendChild(det);
    det.addEventListener('toggle', () => { if (det.open && !tw.firstChild) tw.innerHTML = table(); });
    function table() {
      const h = '<tr><th>' + (CODE ? 'Type' : 'Word class') + '</th>' + S.map(s => `<th class="n">${s.label}</th>`).join('') + '</tr>';
      const b = spec.rows.map(r => '<tr><td>' + (CODE ? `<code>${r.label}</code>` : r.label) + '</td>' + S.map(s => {
        const v = r.v[s.id]; return `<td class="n">${LOG ? fmt(v[0], 2) + ' <span class="sub">(' + v[3].toFixed(3) + '%)</span>' : v[0].toFixed(2) + '%'}</td>`; }).join('') + '</tr>').join('');
      return `<table><thead>${h}</thead><tbody>${b}</tbody></table>` + (LOG ? '<p class="note" style="padding:6px 12px">log₂ ratio to the mean of the five sources; the share of all constructions or words in parentheses.</p>' : '');
    }
    function val(r, s) {          // [x, lo, hi] in the current view
      const v = r.v[s.id];
      if (st.rel === 'mean') return LOG ? [v[0], v[1], v[2]] : [v[0], null, null];
      const h = r.v.human[0];
      return [v[0] - h, null, null];
    }
    function domain(rows) {
      let lo = Infinity, hi = -Infinity;
      rows.forEach(r => S.forEach(s => { const [x, a, b] = val(r, s); lo = Math.min(lo, x, a ?? x); hi = Math.max(hi, x, b ?? x); }));
      if (LOG || st.rel === 'human') { lo = Math.min(lo, 0); hi = Math.max(hi, 0); } else lo = 0;
      const pad = (hi - lo) * 0.04 || 0.5; return [lo - (lo < 0 ? pad : 0), hi + pad];
    }
    function tipText(r, s) {
      const v = r.v[s.id], h = r.v.human;
      let t = `<b>${s.label}</b><br>` + (CODE ? `<code>${r.label}</code>` : r.label);
      if (r.gloss) t += `<br><i>${r.gloss}</i>`;
      if (r.ex) t += `<br>e.g. “${r.ex}”`;
      if (LOG) {
        t += `<br>${fmt(v[0], 2)} log₂ (95%: ${fmt(v[1], 2)} to ${fmt(v[2], 2)}) = ${Math.pow(2, v[0]).toFixed(2)}× the mean of the sources`;
        t += `<br>share: ${v[3].toFixed(3)}%` + (s.id !== 'human' ? ` (human authors: ${h[3].toFixed(3)}%)` : '');
      } else {
        t += `<br>${v[0].toFixed(2)}${spec.unit}` + (s.id !== 'human' ? `<br>${fmt(v[0] - h[0], 2)} points vs human authors (${h[0].toFixed(2)}%)` : '');
      }
      return t;
    }
    function showTip(ev, html) {
      tip.innerHTML = html; tip.hidden = false;
      const bb = box.getBoundingClientRect(), tw_ = tip.offsetWidth, th = tip.offsetHeight;
      let x = ev.clientX - bb.left + 14, y = ev.clientY - bb.top + 14;
      if (x + tw_ > bb.width - 4) x = ev.clientX - bb.left - tw_ - 14;
      if (y + th > bb.height - 4) y = ev.clientY - bb.top - th - 14;
      tip.style.left = Math.max(4, x) + 'px'; tip.style.top = Math.max(4, y) + 'px';
    }
    function draw() {
      [...ctl.children].forEach(b => b.setAttribute('aria-pressed', String(b.dataset.v === st.rel)));
      const rows = st.all ? spec.rows : spec.rows.slice(0, spec.top);
      if (more) more.textContent = st.all ? `Show only the top ${spec.top}` : `Show all ${spec.rows.length}`;
      hint.textContent = (LOG
        ? (st.rel === 'mean' ? '0 = the mean of the five sources; +1 = twice, −1 = half. Lines are 95% intervals from resampling excerpts. '
                             : 'log₂ of each source’s rate divided by the human authors’ rate (0 = as often as the human texts; intervals not shown in this view). ')
        : (st.rel === 'mean' ? '' : 'Percentage points above or below the human authors. '))
        + 'Hover a mark for its value; click a row to zoom into it.';
      const W = Math.max(320, svgWrap.clientWidth || box.clientWidth - 24);
      const LW = Math.min(CODE ? 190 : 120, Math.round(W * 0.36)), RX = W - 10, X0 = LW + 8;
      const [d0, d1] = domain(rows);
      const sx = x => X0 + (x - d0) / (d1 - d0) * (RX - X0);
      const rowH = S.length * SLOT + 2 * PADY;
      const openH = r => 34 + (r.gloss || r.ex ? 18 : 0) + S.length * OPEN_SLOT + 28;
      let H = 26; rows.forEach(r => H += (st.open === r.k ? openH(r) : rowH)); H += 26;
      svgWrap.innerHTML = '';
      const svg = el('svg', { viewBox: `0 0 ${W} ${H}`, role: 'group', 'aria-label': spec.unit + ' by source' }, svgWrap);
      const tk = ticks(d0, d1, Math.max(3, Math.floor((RX - X0) / 70)));
      const axis = (y, below) => tk.forEach(t => { const tx = el('text', { x: sx(t), y: y, 'text-anchor': 'middle', class: 'tick' }, svg); tx.textContent = LOG && st.rel === 'mean' ? (t > 0 ? '+' : '') + t : (t > 0 && st.rel === 'human' ? '+' : '') + t + (LOG ? '' : (st.rel === 'mean' ? '%' : '')); });
      tk.forEach(t => el('line', { x1: sx(t), x2: sx(t), y1: 22, y2: H - 22, class: 'grid' }, svg));
      if (LOG || st.rel === 'human') el('line', { x1: sx(0), x2: sx(0), y1: 22, y2: H - 22, class: 'zero' }, svg);
      axis(14); axis(H - 8);
      let y = 26;
      rows.forEach((r, ri) => {
        const isOpen = st.open === r.k, h = isOpen ? openH(r) : rowH;
        const g = el('g', { class: 'row' + (isOpen ? ' open' : ''), tabindex: 0, role: 'button', 'aria-expanded': String(isOpen),
                            'aria-label': `${r.label}: ${isOpen ? 'collapse' : 'zoom in'}` }, svg);
        el('rect', { x: 0, y: y, width: W, height: h, class: 'stripe' }, g);
        const lab = el('text', { x: LW, y: y + (isOpen ? 20 : rowH / 2 + 4), 'text-anchor': 'end', class: 'lab' + (CODE ? '' : ' plain') }, g);
        lab.textContent = (isOpen ? '▾ ' : '') + r.label;
        if (!isOpen) {
          S.forEach((s, i) => {
            const [x, a, b] = val(r, s), cy = y + PADY + i * SLOT + SLOT / 2;
            if (a != null) el('line', { x1: sx(a), x2: sx(b), y1: cy, y2: cy, stroke: s.color, 'stroke-width': 1.6, 'stroke-opacity': 0.55 }, g);
            shape(g, s.shape, sx(x), cy, 4.4, s.color);
            const hit = el('rect', { x: sx(x) - 8, y: cy - SLOT / 2, width: 16, height: SLOT, fill: 'transparent' }, g);
            hit.addEventListener('mousemove', ev => showTip(ev, tipText(r, s)));
            hit.addEventListener('mouseleave', () => tip.hidden = true);
          });
        } else {
          // zoomed row: its own scale, one labeled line per source
          let zy = y + 30;
          if (r.gloss || r.ex) { const gl = el('text', { x: X0, y: y + 20, class: 'gl' }, g); gl.textContent = [r.gloss, r.ex && '“' + r.ex + '”'].filter(Boolean).join(' — '); zy += 18; }
          let lo = Infinity, hi = -Infinity;
          S.forEach(s => { const [x, a, b] = val(r, s); lo = Math.min(lo, a ?? x, x); hi = Math.max(hi, b ?? x, x); });
          if (LOG || st.rel === 'human') { lo = Math.min(lo, 0); hi = Math.max(hi, 0); }
          const pad = (hi - lo) * 0.12 || 0.1; lo -= pad; hi += pad;
          const zx = x => X0 + (x - lo) / (hi - lo) * (RX - X0 - 70);
          const ztk = ticks(lo, hi, Math.max(3, Math.floor((RX - X0) / 90)));
          ztk.forEach(t => { el('line', { x1: zx(t), x2: zx(t), y1: zy - 4, y2: zy + S.length * OPEN_SLOT, class: 'grid' }, g);
                              const tx = el('text', { x: zx(t), y: zy + S.length * OPEN_SLOT + 14, 'text-anchor': 'middle', class: 'tick' }, g); tx.textContent = (t > 0 && (LOG || st.rel === 'human') ? '+' : '') + t + (!LOG && st.rel === 'mean' ? '%' : ''); });
          if (LOG || st.rel === 'human') el('line', { x1: zx(0), x2: zx(0), y1: zy - 4, y2: zy + S.length * OPEN_SLOT, class: 'zero' }, g);
          S.forEach((s, i) => {
            const [x, a, b] = val(r, s), cy = zy + i * OPEN_SLOT + OPEN_SLOT / 2;
            const nm = el('text', { x: LW, y: cy + 4, 'text-anchor': 'end', class: 'lab plain' }, g); nm.textContent = s.label;
            if (a != null) el('line', { x1: zx(a), x2: zx(b), y1: cy, y2: cy, stroke: s.color, 'stroke-width': 2.5, 'stroke-opacity': 0.6, 'stroke-linecap': 'round' }, g);
            shape(g, s.shape, zx(x), cy, 6, s.color);
            const dl = el('text', { x: zx(b ?? x) + 9, y: cy + 4, class: 'dl' }, g);
            dl.textContent = LOG || st.rel === 'human' ? fmt(x, 2) : x.toFixed(2) + '%';
            const hit = el('rect', { x: X0, y: cy - OPEN_SLOT / 2, width: RX - X0, height: OPEN_SLOT, fill: 'transparent' }, g);
            hit.addEventListener('mousemove', ev => showTip(ev, tipText(r, s)));
            hit.addEventListener('mouseleave', () => tip.hidden = true);
          });
        }
        const toggle = () => { st.open = isOpen ? null : r.k; tip.hidden = true; draw(); const n = svgWrap.querySelectorAll('.row')[ri]; if (n) n.focus({ preventScroll: true }); };
        g.addEventListener('click', toggle);
        g.addEventListener('keydown', ev => { if (ev.key === 'Enter' || ev.key === ' ') { ev.preventDefault(); toggle(); } else if (ev.key === 'Escape' && st.open) { st.open = null; draw(); } });
        y += h;
      });
    }
    draw();
    let last = 0;
    new ResizeObserver(() => { const w = svgWrap.clientWidth; if (Math.abs(w - last) > 4) { last = w; draw(); } }).observe(svgWrap);
  }
  const go = () => document.querySelectorAll('.dp').forEach(init);
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', go); else go();
})();
</script>'''
