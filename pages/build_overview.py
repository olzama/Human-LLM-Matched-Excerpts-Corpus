"""General-audience overview: the data and how much of it the grammar can analyze."""
import json
from pathlib import Path

HERE = Path(__file__).parent
S = json.load(open(HERE / 'pilot_stats.json'))
Bk = json.load(open(HERE / 'pilot_breakdowns.json'))
LEN = json.load(open(HERE / 'lengths.json'))

CORP = ['human', 'claude_sonnet_5_5', 'gemini_3_1_pro', 'gpt_6_sol', 'mistral_large_4']
NAME = {'human': 'Human authors', 'claude_sonnet_5_5': 'Claude Sonnet 5.5', 'gemini_3_1_pro': 'Gemini 3.1 Pro',
        'gpt_6_sol': 'GPT-6 Sol', 'mistral_large_4': 'Mistral Large 4'}
BINS = ['1-20', '21-30', '31-45', '46-60', '61-80', '81-999']
BLABEL = {'1-20': '1–20', '21-30': '21–30', '31-45': '31–45', '46-60': '46–60', '61-80': '61–80', '81-999': 'over 80'}


def pct(a, b, d=0):
    return '—' if not b else f'{100 * a / b:.{d}f}%'


def num(n):
    return f'{n:,}'


def table(head, rows, foot=None, num_cols=None, cls=''):
    num_cols = set(num_cols if num_cols is not None else range(1, len(head)))
    cell = lambda i, x, tag: f'<{tag}{" class=n" if i in num_cols else ""}>{x}</{tag}>'
    h = ''.join(cell(i, x, 'th') for i, x in enumerate(head))
    b = ''.join('<tr>' + ''.join(cell(i, x, 'td') for i, x in enumerate(r)) + '</tr>' for r in rows)
    f = ('<tfoot><tr>' + ''.join(cell(i, x, 'td') for i, x in enumerate(foot)) + '</tr></tfoot>') if foot else ''
    return f'<div class="tw"><table class="{cls}"><thead><tr>{h}</tr></thead><tbody>{b}</tbody>{f}</table></div>'


# --- the data
data_rows = []
for c in CORP:
    L = LEN[c]
    data_rows.append([NAME[c], '298', num(L['words']), num(L['n']), f"{L['mean']:.1f}", f"{L['median']:g}",
                      str(L['max']), pct(L['over45'], L['n'], 1)])
tw = sum(LEN[c]['words'] for c in CORP); tn = sum(LEN[c]['n'] for c in CORP)
data_foot = ['All', num(298 * 5), num(tw), num(tn), f'{tw / tn:.1f}', '', str(max(LEN[c]['max'] for c in CORP)),
             pct(sum(LEN[c]['over45'] for c in CORP), tn, 1)]
data_tbl = table(['Source', 'Excerpts', 'Words', 'Sentences', 'Mean words per sentence', 'Median',
                  'Longest', 'Sentences over 45 words'], data_rows, foot=data_foot)

prep = S['prep']
share2 = lambda a, n: '0' if a == 0 else pct(a, n, 2)     # a true zero reads better as 0 than as 0.00%
dist_rows = [[NAME[c]] + [share2(prep[c]['bins'][b], prep[c]['items']) for b in BINS] for c in CORP]
dist_foot = ['All'] + [pct(sum(prep[c]['bins'][b] for c in CORP), sum(prep[c]['items'] for c in CORP), 2) for b in BINS]
dist_tbl = table(['Source'] + [BLABEL[b] for b in BINS], dist_rows, foot=dist_foot)

# --- exact status of every sentence, from the parsing runs so far
import csv
from collections import Counter, defaultdict
ST = list(csv.DictReader(open('/mnt/kesha/Human-LLM-Matched-Excerpts-Corpus/analysis-test/sentence-status.tsv'),
                         delimiter='\t'))
RES = ('oom', 'timeout', 'oom+timeout', 'crash')
def kind(r):
    s = r['status']
    return 'parsed' if s == 'parsed' else 'none' if s == 'no-analysis' else 'res' if s in RES else \
        'over' if s == 'not-attempted:over-limit' else 'pending'
LB = [(1, 20, '1–20'), (21, 30, '21–30'), (31, 45, '31–45'), (46, 60, '46–60'), (61, 65, '61–65'), (66, 9999, 'over 65')]
lb = lambda w: next(l for a_, b_, l in LB if a_ <= w <= b_)
by_src = defaultdict(Counter); by_src_short = defaultdict(Counter); by_len = defaultdict(Counter)
by_len_src = defaultdict(Counter); by_work = defaultdict(Counter)
for r in ST:
    k = kind(r); w = int(r['words']); c = r['corpus']
    by_src[c][k] += 1; by_len[lb(w)][k] += 1; by_len_src[(lb(w), c)][k] += 1
    if w <= 45:
        by_src_short[c][k] += 1
        by_work[(r['excerpt_id'].rsplit('_', 1)[0], c)][k] += 1
tot = lambda d: sum(d.values())
allc = lambda f: sum((f(c) for c in CORP), Counter())

def short_row(lab, d):
    return [lab, num(tot(d)), num(d['parsed']), num(d['none']), num(d['res']), pct(d['parsed'], tot(d), 1)]
short_tbl = table(['Source', 'Sentences of 1–45 words', 'Analyzed', 'No analysis', 'Out of memory or time', 'Coverage'],
                  [short_row(NAME[c], by_src_short[c]) for c in CORP],
                  foot=short_row('All', allc(lambda c: by_src_short[c])))

def all_row(lab, d):
    done = d['parsed'] + d['none'] + d['res']
    return [lab, num(tot(d)), num(d['parsed']), num(d['none']), num(d['res'] + d['pending']), num(d['over']),
            pct(d['parsed'], tot(d), 1)]
all_tbl = table(['Source', 'All sentences', 'Analyzed', 'No analysis', 'Out of memory or time', 'Over 65 words',
                 'Analyzed'],
                [all_row(NAME[c], by_src[c]) for c in CORP], foot=all_row('All', allc(lambda c: by_src[c])))

def len_row(l):
    d = by_len[l]; tried = d['parsed'] + d['none'] + d['res']
    return [l, num(tot(d)), num(tried), num(d['parsed']), num(d['none']), num(d['res']),
            pct(d['parsed'], tried, 1) if l != 'over 65' else 'not run']
_lt = sum((by_len[l] for _, _, l in LB), Counter()); _ltr = _lt['parsed'] + _lt['none'] + _lt['res']
len_tbl = table(['Length (words)', 'Sentences', 'Run', 'Analyzed', 'No analysis', 'Out of memory or time',
                 'Analyzed / run'], [len_row(l) for _, _, l in LB],
                foot=['All', num(tot(_lt)), num(_ltr), num(_lt['parsed']), num(_lt['none']), num(_lt['res']),
                      pct(_lt['parsed'], _ltr, 1)])

def ls_cell(l, c):
    d = by_len_src[(l, c)]; tried = d['parsed'] + d['none'] + d['res']
    return pct(d['parsed'], tried, 1) + f' <span class="sub">of {num(tried)}</span>' if tried else '·'
ls_tbl = table(['Length (words)'] + [NAME[c] for c in CORP],
               [[l] + [ls_cell(l, c) for c in CORP] for _, _, l in LB[:5]])

works = sorted({w for w, _ in by_work})
def wcell(w, c):
    d = by_work.get((w, c))
    return pct(d['parsed'], tot(d)) if d and tot(d) else '·'
w_rows = []
for w in works:
    author, novel = w.split('_', 1)
    a_ = sum((by_work.get((w, c), Counter()) for c in CORP), Counter())
    w_rows.append([f'{author.capitalize()} · <i>{novel}</i>'] + [wcell(w, c) for c in CORP]
                  + [num(tot(a_)), pct(a_['parsed'], tot(a_))])
_wall = allc(lambda c: by_src_short[c])
w_tbl = table(['Work (author · novel)'] + [NAME[c] for c in CORP] + ['Sentences', 'All sources'], w_rows,
              foot=[f'All {len(works)} novels'] + [pct(by_src_short[c]['parsed'], tot(by_src_short[c])) for c in CORP]
              + [num(tot(_wall)), pct(_wall['parsed'], tot(_wall))], cls='dense')
by_work_all = {w: sum((by_work.get((w, c), Counter()) for c in CORP), Counter()) for w in works}
wcov = sorted(by_work_all.items(),
              key=lambda kv: kv[1]['parsed'] / tot(kv[1]))
W_LO = 100 * wcov[0][1]['parsed'] / tot(wcov[0][1]); W_HI = 100 * wcov[-1][1]['parsed'] / tot(wcov[-1][1])
W_LO_NAME = wcov[0][0].split('_', 1)[0].capitalize(); W_HI_NAME = wcov[-1][0].split('_', 1)[0].capitalize()

charts = {
    'bySource': [{'label': NAME[c], 'v': round(100 * by_src_short[c]['parsed'] / tot(by_src_short[c]), 1)} for c in CORP],
    'byLength': [{'label': l, 'v': round(100 * by_len[l]['parsed'] / max(1, by_len[l]['parsed'] + by_len[l]['none'] + by_len[l]['res']), 1),
                  'n': by_len[l]['parsed'] + by_len[l]['none'] + by_len[l]['res']} for _, _, l in LB[:5]],
}
SHORT_SHARE = 100 * tot(_wall) / tot(allc(lambda c: by_src[c]))
SHORT_RES = sum(by_src_short[c]['res'] for c in CORP)

charts['byLength'] = [r for r in charts['byLength'] if r['n']]        # leave out bands not run yet
for r in charts['byLength']:
    if r['label'] == '61–65':
        r['label'] = '61–65'


def bars(rows, lo):
    """Horizontal bars on an axis from lo% to 100%; the scale row and a note say where the axis starts."""
    out = []
    for r in rows:
        tip = f"{r['label']}: {r['v']:.1f}%" + (f" of {r['n']:,} sentences run" if r.get('n') else '')
        w = max(0.0, (r['v'] - lo) / (100 - lo) * 100)
        out.append(f'<div class="hbar"><span class="lab">{r["label"]}</span><div class="track" title="{tip}">'
                   f'<div class="fill" style="width:{w:.1f}%"></div></div><span class="val">{r["v"]:.1f}%</span></div>')
    mid = (lo + 100) / 2
    out.append(f'<div class="scale"><span></span><div><span>{lo:g}%</span><span>{mid:g}%</span><span>100%</span></div>'
               f'<span></span></div><p class="axisnote">The axis starts at {lo:g}%, not at 0, so that the differences are visible.</p>')
    return ''.join(out)


AXIS = {'bySource': 90, 'byLength': 50}
BARS = {k: bars(v, AXIS[k]) for k, v in charts.items()}
# --- analysis results: sections built by build_test_plots.py, merged into this page
import re as _re, shutil as _sh
import dotplots as _dp
TP = HERE / 'test-plots'
_tp = (TP / 'index.html').read_text()
ANALYSIS = ''.join(_re.search(rf'<section id="{sid}">.*?</section>', _tp, _re.S).group(0) + '\n\n'
                   for sid in ('constructions', 'lexical', 'diversity', 'mal'))
ANALYSIS = ANALYSIS.replace('<h2>Syllables and the Menzerath–Altmann law</h2>', '<h2>Syllables and the Menzerath–Altmann law</h2>')
_scope = _re.search(r'<section class="callout" aria-labelledby="scope">.*?<ul>(.*?)</ul>', _tp, _re.S).group(1)
COMPARE_URL = __import__('os').environ.get('COMPARE_PAGE_URL', '#')
OUTDIR = HERE / 'results-page'
if OUTDIR.exists():
    _sh.rmtree(OUTDIR)
_sh.copytree(TP / 'img', OUTDIR / 'img')

html = f"""<title>Literary Corpus Results</title>
<meta name="claude:viewport-fit-sides" content="cover">
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Source+Serif+4:opsz,wght@8..60,400;8..60,600&family=IBM+Plex+Sans:wght@400;500;600&display=swap">
<style>
/* Layout: one calm reading column; each chart sits beside or above the table that holds its exact numbers. */
:root {{
  --bg: #f8f7f3; --surface: #ffffff; --fg: #1d1c1a; --muted: #5f5d58; --rule: #dedbd2;
  --bar: #2a78d6; --track: #ecebe5; --link: #1c5cab;
  --display: "Source Serif 4", Georgia, serif; --body: "IBM Plex Sans", system-ui, sans-serif;
}}
@media (prefers-color-scheme: dark) {{ :root:not([data-theme="light"]) {{
  --bg: #171716; --surface: #1f1f1d; --fg: #edece6; --muted: #aaa89f; --rule: #36352f;
  --bar: #3987e5; --track: #2c2b28; --link: #86b6ef; color-scheme: dark }} }}
:root[data-theme="dark"] {{
  --bg: #171716; --surface: #1f1f1d; --fg: #edece6; --muted: #aaa89f; --rule: #36352f;
  --bar: #3987e5; --track: #2c2b28; --link: #86b6ef; color-scheme: dark }}
body {{ background: var(--bg); color: var(--fg); font: 15.5px/1.65 var(--body);
  padding-left: max(16px, env(safe-area-inset-left, 0px)); padding-right: max(16px, env(safe-area-inset-right, 0px));
  padding-block: 36px 72px; }}
main {{ max-width: 900px; margin: 0 auto; display: grid; gap: 44px; }}
header {{ display: grid; gap: 10px; }}
h1 {{ font: 600 clamp(30px, 4.5vw, 44px)/1.12 var(--display); margin: 0; text-wrap: balance; }}
h2 {{ font: 600 23px/1.25 var(--display); margin: 0; text-wrap: balance; }}
h3 {{ font: 600 15px/1.35 var(--body); margin: 0; }}
section {{ display: grid; gap: 14px; min-width: 0; }}
p {{ margin: 0; max-width: 66ch; }}
.lede {{ font-size: 18px; max-width: 64ch; }}
.meta {{ color: var(--muted); font-size: 13.5px; }}
a {{ color: var(--link); }}
a:focus-visible {{ outline: 2px solid var(--link); outline-offset: 2px; }}
.tw {{ overflow-x: auto; border: 1px solid var(--rule); border-radius: 6px; background: var(--surface); }}
table {{ border-collapse: collapse; width: 100%; font-size: 14px; font-variant-numeric: tabular-nums; }}
th, td {{ padding: 8px 12px; text-align: left; border-bottom: 1px solid var(--rule); vertical-align: top; }}
th {{ font-weight: 600; font-size: 12.5px; color: var(--muted); background: var(--bg); }}
td.n, th.n {{ text-align: right; white-space: nowrap; }}
tbody tr:last-child td {{ border-bottom: 0; }}
tfoot td {{ font-weight: 600; border-top: 1px solid var(--fg); }}
table.dense td, table.dense th {{ padding: 4px 10px; font-size: 13px; }}
.note {{ font-size: 13.5px; color: var(--muted); max-width: 70ch; }}
.pair {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(300px, 1fr)); gap: 22px; align-items: start; }}
.pair > * {{ min-width: 0; }}
.chart {{ background: var(--surface); border: 1px solid var(--rule); border-radius: 6px; padding: 16px 16px 12px; display: grid; gap: 10px; }}
.hbar {{ display: grid; grid-template-columns: minmax(96px, 34%) 1fr 56px; gap: 10px; align-items: center; font-size: 13.5px; }}
.hbar .lab {{ min-width: 0; overflow-wrap: anywhere; }}
.hbar .val {{ text-align: right; font-variant-numeric: tabular-nums; color: var(--fg); }}
.track {{ background: var(--track); border-radius: 4px; height: 16px; min-width: 0; }}
.fill {{ background: var(--bar); height: 100%; border-radius: 4px; }}
.scale {{ display: grid; grid-template-columns: minmax(96px, 34%) 1fr 56px; gap: 10px; font-size: 11.5px; color: var(--muted); }}
.sub {{ color: var(--muted); font-size: 11.5px; }}
.axisnote {{ font-size: 12px; color: var(--muted); margin: 0; }}
.scale div {{ display: flex; justify-content: space-between; }}
details {{ border: 1px solid var(--rule); border-radius: 6px; background: var(--surface); }}
summary {{ cursor: pointer; padding: 12px 14px; font-weight: 600; }}
summary:focus-visible {{ outline: 2px solid var(--link); }}
details .tw {{ border: 0; border-top: 1px solid var(--rule); border-radius: 0; max-height: 520px; overflow: auto; }}
.callout {{ background: var(--surface); border: 1px solid var(--rule); border-left: 4px solid var(--bar); border-radius: 6px; padding: 18px 20px; gap: 10px; }}
.callout ul {{ margin: 0; padding-left: 20px; display: grid; gap: 6px; max-width: 68ch; }}
.basis {{ display: inline-block; vertical-align: middle; margin-left: 8px; font: 500 12px/1 var(--body); letter-spacing: .03em; color: var(--muted); border: 1px solid var(--rule); border-radius: 999px; padding: 4px 9px; background: var(--surface); }}
.summary {{ background: var(--surface); border: 1px solid var(--rule); border-left: 4px solid var(--bar); border-radius: 6px;
  padding: 14px 18px; display: grid; gap: 8px; }}
.summary ul {{ margin: 0; padding-left: 20px; display: grid; gap: 6px; max-width: 74ch; }}
figure {{ margin: 0; display: grid; gap: 10px; min-width: 0; }}
figcaption {{ display: grid; gap: 4px; }}
figcaption p {{ font-size: 14px; color: var(--muted); max-width: 74ch; }}
.img {{ background: #ffffff; border: 1px solid var(--rule); border-radius: 6px; padding: 8px; overflow-x: auto; }}
.img img {{ display: block; width: 100%; height: auto; min-width: 560px; }}
code {{ font-size: 13px; }}
nav ul {{ margin: 0; padding-left: 20px; columns: 2; font-size: 14px; }}
@media (max-width: 600px) {{ nav ul {{ columns: 1; }} }}
.part {{ font: 600 13px/1.3 var(--body); letter-spacing: .06em; text-transform: uppercase; color: var(--muted);
  border-top: 2px solid var(--fg); padding-top: 10px; }}
dl {{ display: grid; grid-template-columns: max-content 1fr; gap: 6px 16px; margin: 0; max-width: 70ch; }}
dt {{ font-weight: 600; }} dd {{ margin: 0; }}
@media (max-width: 520px) {{ dl {{ grid-template-columns: 1fr; }} dt {{ margin-top: 6px; }} }}
</style>

<main>
<header>
  <h1>Literary corpus: coverage and first results</h1>
  <p class="lede">The corpus pairs passages from English novels published between 1838 and 1921 with passages that four AI models wrote on the same themes. Each sentence is run through a detailed, hand-built grammar of English, which either finds a complete grammatical analysis for it or does not. This page describes the data, the share of sentences that receive an analysis, and first results on how the AI texts differ from the human ones in syntax, vocabulary and the Menzerath–Altmann law.</p>
  <p class="meta">23 November 2026 · comparison with the news results of llm-syntax: <a href="{COMPARE_URL}">news vs novels</a></p>
</header>

<nav aria-label="Sections"><ul>
  <li><a href="#basis">Where these numbers come from</a></li>
  <li><a href="#data">The data</a></li>
  <li><a href="#cov-short">Coverage</a></li>
  <li><a href="#results">First results</a></li>
  <li><a href="#constructions">Constructions</a></li>
  <li><a href="#lexical">Word classes and lexical types</a></li>
  <li><a href="#diversity">Diversity</a></li>
  <li><a href="#mal">Syllables and the Menzerath–Altmann law</a></li>
</ul></nav>

<section class="callout" aria-labelledby="basis">
  <h2 id="basis">Where these numbers come from</h2>
  <p><strong>Analysis is complete for every sentence of up to 65 words, and every figure on this page is an exact count.</strong></p>
  <ul>
    <li><strong>Sentences of up to 45 words</strong> ({SHORT_SHARE:.0f}% of the corpus) have all been run, and those that ran out of memory have been retried three times with more memory, the last time with the largest memory setting. The {SHORT_RES} that still failed are final.</li>
    <li><strong>Sentences of 46 to 60 words</strong> have all been run, and those that ran out of memory have been retried twice with more memory, the last time with the largest memory setting. <strong>Sentences of 61 to 65 words</strong> have all been run with the largest memory setting.</li>
    <li><strong>Sentences over 65 words</strong> are not analyzed: in tests, none could be analyzed even with the largest memory setting.</li>
  </ul>
  <p>The earlier version of this page gave estimates from a small test sample; those are superseded.</p>
</section>

<section id="data">
  <h2>The data <span class="basis">full corpus</span></h2>
  <p>Each of the five sources contributes 298 passages of about 1,500 words. For every human passage, each AI model was given three theme words taken from it and asked for an original passage in the style of a novel from the period, so every AI passage has a human counterpart from a specific novel. The five sources are closely matched in total words, but they package those words into sentences very differently.</p>
  {data_tbl}
  <p class="note">Sentences come from the corpus’s own sentence splitting, additionally split wherever a paragraph ends. Titles, chapter headings and scene-break markers are left out, since they are not prose sentences.</p>
  <h3>Share of each source’s sentences, by length in words</h3>
  {dist_tbl}
  <p>GPT-6 Sol and Gemini 3.1 Pro write short and medium sentences almost exclusively. Claude Sonnet 5.5 and Mistral Large 4 write many long, elaborate sentences, more than the human authors do, although the longest single sentences come from the novels.</p>
</section>

<p class="part">Part 1 · Coverage</p>

<section id="cov-short">
  <h2>Coverage of sentences up to 45 words <span class="basis">after memory retries</span></h2>
  <p>Coverage is the share of sentences for which the grammar finds a complete analysis. A sentence can miss out for two reasons: the grammar has no rule for something in it (“no analysis”), or analyzing it exceeds the computer’s memory or time limit, in which case it is retried with more memory.</p>
  <div class="pair">
    <div class="chart" role="img" aria-label="Coverage of sentences up to 45 words, by source; exact values in the table below.">
      <h3>Coverage of sentences up to 45 words, by source</h3>
      {BARS["bySource"]}
    </div>
    <p>The grammar analyzes the great majority of these sentences in every source. GPT-6 Sol, which writes the shortest sentences, is covered best; the human novels are covered least, followed by Mistral Large 4. Almost all the sentences that miss out have no analysis; only a few are still waiting for a retry with more memory.</p>
  </div>
  {short_tbl}
</section>

<section>
  <h2>Coverage by sentence length <span class="basis">sentences run</span></h2>
  <div class="pair">
    <div class="chart" role="img" aria-label="Share of sentences analyzed, by sentence length; exact values in the table below.">
      <h3>Share analyzed of the sentences run, by length in words</h3>
      {BARS["byLength"]}
    </div>
    <p>Sentence length is the main factor. Short sentences are almost always analyzed, and the share falls steadily with length. Both kinds of failure grow with length: sentences with no analysis become more common, and from about 30 words on, more and more sentences also exceed the memory limit. Above 45 words, memory becomes the main obstacle. All bands up to 65 words are complete, with every memory retry.</p>
  </div>
  {len_tbl}
  <h3>Coverage at the same length, by source</h3>
  <p>Comparing sources at the same sentence length separates the effect of length from everything else. At every length GPT-6 Sol is covered best, and the spread between sources widens as sentences get longer. Up to 45 words the human novels are covered least; above 45 words Mistral Large 4 falls below them, and Gemini 3.1 Pro and GPT-6 Sol have too few such sentences to compare reliably. Claude Sonnet 5.5’s overall figure is held down by its many long sentences: among sentences of 1–20 words it is covered second best.</p>
  {ls_tbl}
  <p class="note">Share analyzed of the sentences run, with the number run in small type.</p>
</section>

<section>
  <h2>Coverage of the whole corpus <span class="basis">all sentences</span></h2>
  <p>Counting every sentence, including those over 65 words, which are not parsed, gives the share of the whole corpus analyzed. The length limit costs Claude Sonnet 5.5 most, since it writes the most very long sentences.</p>
  {all_tbl}
</section>

<section>
  <h2>Coverage by literary work <span class="basis">sentences up to 45 words</span></h2>
  <p>The corpus draws on {len(works)} novels, and each AI passage is tied to the novel its themes came from. Coverage of the human passages varies by novel much more than coverage of the AI passages does. Most novels lie close to the average, but William Morris’s three novels, written in a deliberately archaic English, stand far below it. The AI passages written on the same themes dip only slightly for these novels, since the models write in their own style.</p>
  <details>
    <summary>Coverage per novel and source</summary>
    <p class="note" style="padding: 0 14px 12px">Share of sentences of up to 45 words analyzed, per novel and source; “Sentences” counts all sources together.</p>
    {w_tbl}
  </details>
</section>

<p class="part" id="results">Part 2 · First results</p>

<section class="callout" aria-labelledby="scope">
  <h2 id="scope">What the results rest on</h2>
  <ul>{_scope}  <li>Sentences over 65 words, about 1% of the corpus, are not analyzed, so the longest and most complex
    sentences are under-represented, most of all for Claude Sonnet 5.5.</li>
  </ul>
</section>

{ANALYSIS}
<section>
  <h2>Glossary</h2>
  <dl>
    <dt>Sentence</dt><dd>A unit from the corpus’s sentence splitting, further split at paragraph breaks.</dd>
    <dt>Analyzed</dt><dd>The grammar found at least one complete grammatical structure for the whole sentence; the most likely one is kept.</dd>
    <dt>Coverage</dt><dd>Analyzed sentences as a share of all sentences.</dd>
    <dt>No analysis</dt><dd>The grammar ran to completion and found no complete structure.</dd>
    <dt>Out of memory or time</dt><dd>The analysis was stopped at a memory or time limit; such sentences are retried with more memory.</dd>
  </dl>
</section>
</main>
{_dp.ASSETS}
"""
out = OUTDIR / 'index.html'
out.write_text(html)
print(out, len(html))
