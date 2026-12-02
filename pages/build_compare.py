"""Build the news-vs-novels comparison page (separate artifact)."""
import collections
import csv
import json
import re
import shutil
import scatter
import statistics as st
from pathlib import Path

ROOT = Path('/mnt/kesha/Human-LLM-Matched-Excerpts-Corpus')
CMP = ROOT / 'analysis-test' / 'compare'
EQ = ROOT / 'analysis-test' / 'eq'
NEWS = Path('/mnt/kesha/llm-syntax-data/tsdb/2025-tiered/merged/counts/frequencies-2025-ours.json')  # our parses of llm-syntax's news
OUT = Path(__file__).parent / 'llm-syntax-compare'
SOURCES = {k: v for k, v in json.load(open('/mnt/kesha/lenka-fork/analysis/sources.json')).items() if not k.startswith('_')}
LIT = ['human', 'claude_sonnet_5_5', 'gemini_3_1_pro', 'gpt_6_sol', 'mistral_large_4']
TEST_PAGE = __import__('os').environ.get('RESULTS_PAGE_URL', '#')
PAPER = 'https://arxiv.org/abs/2605.06030'
STAMP = '2 December 2026, 12:00'
EQN = json.load(open(EQ / 'equalize.json'))['sentences_per_subcorpus']
NEWS_M = ['NYT-2025-human', 'GPT4o-2025-llm', 'Llama70B-2025-llm', 'Qwen72B-2025-llm', 'Qwen32B-2025-llm',
          'Qwen14B-2025-llm', 'Mistral7B_i-2025-llm']
NEWS_LABEL = {'NYT-2025-human': 'NYT 2025 (human)', 'Qwen14B-2025-llm': 'Qwen 2.5 14B', 'Qwen32B-2025-llm': 'Qwen 2.5 32B',
              'Qwen72B-2025-llm': 'Qwen 2.5 72B', 'Llama70B-2025-llm': 'Llama 3.3 70B',
              'Mistral7B_i-2025-llm': 'Mistral 7B v0.3', 'GPT4o-2025-llm': 'GPT-4o'}

# First pass (16 GB / 120 s) on sentences of up to 45 words, same ERG and ACE for both genres.
fp = collections.defaultdict(collections.Counter)
for r in csv.DictReader(open(ROOT / 'analysis-test' / 'sentence-status.tsv'), delimiter='\t'):
    if r['length_band'] == '1-45' and r['attempts'].startswith('short16'):
        o = r['attempts'].split(' ')[0].split(':')[1]
        fp[r['corpus']]['parsed' if o == 'parsed' else 'none' if o == 'no-analysis' else 'res'] += 1
for r in csv.DictReader(open(Path(__file__).parent / 'firstpass.tsv'), delimiter='\t'):
    if r['group'].startswith('news:'):
        fp[r['group'][5:].replace('Quen14B', 'Qwen14B')].update(parsed=int(r['parsed']), none=int(r['no-parse']), res=int(r['resource']))
# Analyzed after the 28 GB / 300 s retry of the first pass's memory and time failures, same step in both genres.
fp28 = collections.Counter()
for r in csv.DictReader(open(ROOT / 'analysis-test' / 'sentence-status.tsv'), delimiter='\t'):
    if r['length_band'] == '1-45' and r['attempts'].startswith('short16'):
        if any(a.split(':')[1] == 'parsed' for a in r['attempts'].split(' ') if a.startswith(('short16', 'short28'))):
            fp28[r['corpus']] += 1
for r in csv.DictReader(open(Path(__file__).parent / 'news28.tsv'), delimiter='\t'):
    fp28[r['source'].replace('Quen14B', 'Qwen14B')] += int(r['parsed'])
for k in list(fp):
    if not k.startswith(tuple(LIT)):
        fp28[k] += fp[k]['parsed']
# Analyzed after the 60 GB / 600 s retry of what the 28 GB retry left (same step in both genres).
fp60 = collections.Counter(fp28)
for r in csv.DictReader(open(ROOT / 'analysis-test' / 'sentence-status.tsv'), delimiter='\t'):
    if r['length_band'] == '1-45' and r['attempts'].startswith('short16'):
        if any(a.split(':')[1] == 'parsed' for a in r['attempts'].split('; ') if a.startswith('retry60')):
            fp60[r['corpus']] += 1
for r in csv.DictReader(open(Path(__file__).parent / 'news60.tsv'), delimiter='\t'):
    fp60[r['source'].replace('Quen14B', 'Qwen14B')] += int(r['parsed'])
# Analyzed after the final 120 GB / 1800 s retry of what the 60 GB retry left (same step in both genres).
fp120 = collections.Counter(fp60)
for r in csv.DictReader(open(ROOT / 'analysis-test' / 'sentence-status.tsv'), delimiter='\t'):
    if r['length_band'] == '1-45' and r['attempts'].startswith('short16'):
        if any(a.split(':')[1] == 'parsed' for a in r['attempts'].split('; ') if a.startswith('short120')):
            fp120[r['corpus']] += 1
for r in csv.DictReader(open(Path(__file__).parent / 'news120.tsv'), delimiter='\t'):
    fp120[r['source'].replace('Quen14B', 'Qwen14B')] += int(r['parsed'])
FP_LABEL = dict(NEWS_LABEL, **{'TinyLlama-2025-llm': 'TinyLlama 1.1B'})


def fp_row(k, genre, label):
    c = fp[k]; n = sum(c.values())
    return [label, genre, f'{n:,}'] + [f'{100 * c[x] / n:.1f}%' for x in ('parsed', 'none', 'res')] + [f'{100 * fp28[k] / n:.1f}%', f'{100 * fp60[k] / n:.1f}%', f'{100 * fp120[k] / n:.1f}%']


fp_rows = [fp_row(c, 'novels', SOURCES[c]['label']) for c in LIT] + \
          [fp_row(m, 'news', FP_LABEL[m]) for m in NEWS_M + ['TinyLlama-2025-llm']]

if OUT.exists():
    shutil.rmtree(OUT)
(OUT / 'img').mkdir(parents=True)

summary = json.load(open(CMP / 'compare-summary.json'))
lab = lambda c: SOURCES[c]['label']


def table(head, rows, num_from=1, foot=None):
    cell = lambda i, x, t: f'<{t}{" class=n" if i >= num_from else ""}>{x}</{t}>'
    h = ''.join(cell(i, x, 'th') for i, x in enumerate(head))
    b = ''.join('<tr>' + ''.join(cell(i, x, 'td') for i, x in enumerate(r)) + '</tr>' for r in rows)
    f = ('<tfoot><tr>' + ''.join(cell(i, x, 'td') for i, x in enumerate(foot)) + '</tr></tfoot>') if foot else ''
    return f'<div class="tw"><table><thead><tr>{h}</tr></thead><tbody>{b}</tbody>{f}</table></div>'


fp_tbl = table(['Source', 'Genre', 'Sentences (1–45 words)', 'Analyzed', 'No analysis', 'Out of memory or time', 'Analyzed after the 28 GB retry', 'Analyzed after the 60 GB retry', 'Analyzed after the 120 GB retry'], fp_rows, num_from=2)

# 61-65 words, run directly at the largest memory setting (120 GB / 1800 s) in both genres.
import sys as _sys
_sys.path.insert(0, '/mnt/kesha/lenka-fork/scripts')
from delphin import itsdb as _itsdb
import parse_tiered as _pt
L65 = collections.defaultdict(collections.Counter)
for r in csv.DictReader(open(ROOT / 'analysis-test' / 'sentence-status-summary.tsv'), delimiter='\t'):
    if r['length_band'] == '61-65':
        for g in ('novels', 'novels-human' if r['corpus'] == 'human' else None):
            if g:
                L65[g].update(parsed=int(r['parsed']), none=int(r['no-analysis']),
                              res=sum(int(r[k]) for k in ('oom', 'timeout', 'oom+timeout', 'crash')))
NEWS_L65 = Path('/mnt/kesha/llm-syntax-data/tsdb/2025-tiered/results/news-long-61-65-120g')
for prof in sorted(NEWS_L65.glob('*/*')):
    for row in _itsdb.TestSuite(prof)['parse']:
        o = _pt.outcome(row); k = 'parsed' if o == 'parsed' else 'none' if o == 'no-parse' else 'res'
        L65['news'][k] += 1
        if prof.parent.name == 'NYT-2025-human':
            L65['news-human'][k] += 1


def l65_row(label, c):
    n = sum(c.values())
    return [label, f'{n:,}'] + [f'{100 * c[x] / n:.1f}%' for x in ('parsed', 'none', 'res')]


l65_tbl = table(['Sentences of 61–65 words', 'Sentences', 'Analyzed', 'No analysis', 'Out of memory or time'],
                [l65_row('Novels, all sources', L65['novels']), l65_row('Novels, human authors', L65['novels-human']),
                 l65_row('News, all sources', L65['news']), l65_row('News, NYT (human)', L65['news-human'])])

# 46-60 words, first run at 28 GB / 300 s in both genres.
L60 = collections.defaultdict(collections.Counter)
L60R = collections.Counter()  # analyzed after the 60 GB / 600 s retry
L120R = collections.Counter()  # analyzed after the 120 GB / 1800 s retry
for r in csv.DictReader(open(ROOT / 'analysis-test' / 'sentence-status.tsv'), delimiter='\t'):
    if r['length_band'] == '46-60' and r['attempts'].startswith('long28'):
        o = r['attempts'].split(' ')[0].split(':')[1]
        k = 'parsed' if o == 'parsed' else 'none' if o == 'no-analysis' else 'res'
        L60['novels'][k] += 1
        p60 = any(a.split(':')[1] == 'parsed' for a in r['attempts'].split('; ') if a.startswith(('long28', 'long60')))
        p120 = any(a.split(':')[1] == 'parsed' for a in r['attempts'].split('; '))
        L60R['novels'] += p60
        L120R['novels'] += p120
        if r['corpus'] == 'human':
            L60['novels-human'][k] += 1
            L60R['novels-human'] += p60
            L120R['novels-human'] += p120
for r in csv.DictReader(open(Path(__file__).parent / 'news4660.tsv'), delimiter='\t'):
    c = dict(parsed=int(r['parsed']), none=int(r['no-parse']), res=int(r['resource']) + int(r['crash']))
    L60['news'].update(c)
    if r['source'] == 'NYT-2025-human':
        L60['news-human'].update(c)
    L60R['news'] += c['parsed']
    if r['source'] == 'NYT-2025-human':
        L60R['news-human'] += c['parsed']
for r in csv.DictReader(open(Path(__file__).parent / 'news4660-60g.tsv'), delimiter='\t'):
    L60R['news'] += int(r['parsed'])
    if r['source'] == 'NYT-2025-human':
        L60R['news-human'] += int(r['parsed'])
L120R['news'] += L60R['news']
L120R['news-human'] += L60R['news-human']
for r in csv.DictReader(open(Path(__file__).parent / 'news4660-120g.tsv'), delimiter='\t'):
    L120R['news'] += int(r['parsed'])
    if r['source'] == 'NYT-2025-human':
        L120R['news-human'] += int(r['parsed'])
l60_row = lambda label, g: l65_row(label, L60[g]) + [f"{100 * L60R[g] / sum(L60[g].values()):.1f}%",
                                                     f"{100 * L120R[g] / sum(L60[g].values()):.1f}%"]
l60_tbl = table(['Sentences of 46–60 words', 'Sentences', 'Analyzed', 'No analysis', 'Out of memory or time',
                 'Analyzed after the 60 GB retry', 'Analyzed after the 120 GB retry'],
                [l60_row('Novels, all sources', 'novels'), l60_row('Novels, human authors', 'novels-human'),
                 l60_row('News, all sources', 'news'), l60_row('News, NYT (human)', 'news-human')])

# diversity tables from compare-diversity.md
div_md = open(CMP / 'compare-diversity.md').read()
div_rows = {}
for block in re.split(r'\n### ', div_md):
    if not block.strip():
        continue
    title = block.split('\n', 1)[0].replace(' (punctuation excluded)', '')
    for corpus_block in re.findall(r'\*\*(.+?)\*\*, ([\d,]+) tokens per sample\n\n(.*?)(?=\n\*\*|\Z)', block, re.S):
        name, n, tbl = corpus_block
        rows = [[c.strip() for c in l.strip().strip('|').split('|')] for l in tbl.strip().split('\n')[2:]]
        div_rows[(title, name)] = (n, rows)


def div_table(title):
    blocks = []
    for (t, name), (n, rows) in div_rows.items():
        if t != title:
            continue
        short = 'News 2025' if name.startswith('News') else 'Novels'
        blocks.append(f'<h4>{short} ({n} tokens per source)</h4>' +
                      table(['Source', 'Shannon', 'Simpson', 'Human minus source (Shannon)'], rows))
    return '<div class="pair">' + ''.join(f'<div>{b}</div>' for b in blocks) + '</div>'


# correlation table
corr_rows = []
for ph, title in (('constr', 'Constructions'), ('lextype', 'Lexical types')):
    s = summary[ph]
    corr_rows.append([title, str(s['types_compared']), f"{s['spearman_rho']:+.2f}",
                      *[f"{s['spearman_per_literary_model'][c]:+.2f}" for c in LIT[1:]],
                      f"{s['both_beyond_0.3_same_direction']} / {s['both_beyond_0.3_opposite_direction']}"])
corr_tbl = table(['', 'Types compared', 'All four models'] + [lab(c) for c in LIT[1:]] +
                 ['Same / opposite direction (|log₂| > 0.3 in both)'], corr_rows)

# punctuation per 1,000 words
lt = collections.defaultdict(collections.Counter)
for line in open(EQ / 'counts-by-excerpt.jsonl'):
    r = json.loads(line)
    lt[r['corpus']].update(r['lextype'])
news_lt = json.load(open(NEWS))['lextype']
PUN = [('pt_-_s-dash_le', 'dash'), ('pt_-_semicolon_le', 'semicolon'), ('pt_-_dqleft_le', 'opening double quote')]
semi_news = next((t for t in news_lt['NYT-2025-human'] if 'semi' in t), 'pt_-_semicolon_le')
pun_rows = []
for c in LIT:
    n = sum(lt[c].values())
    pun_rows.append([f'{lab(c)} (novels)'] + [f'{1000 * lt[c][t] / n:.2f}' for t, _ in PUN])
for m in NEWS_M:
    n = sum(news_lt[m].values())
    keys = ['pt_-_s-dash_le', semi_news, 'pt_-_dqleft_le']
    pun_rows.append([f'{NEWS_LABEL[m]} (news)'] + [f'{1000 * news_lt[m].get(t, 0) / n:.2f}' for t in keys])
pun_tbl = table(['Source'] + [f'{name} per 1,000 words' for _, name in PUN], pun_rows)

# sentence length and fragments
length_rows = []
frag = collections.defaultdict(list)
for r in csv.DictReader(open(EQ / 'sentences.tsv'), delimiter='\t'):
    if r['parsed'] == '1':
        frag[r['corpus']].append(r['n_clauses'] == '0')
for c in LIT:
    L = [len(json.loads(l)['text_norm'].split()) for l in open(ROOT / 'data' / 'items' / f'{c}.jsonl')]
    length_rows.append([f'{lab(c)} (novels)', f'{st.mean(L):.1f}', f'{100 * sum(n <= 15 for n in L) / len(L):.0f}%',
                        f'{100 * sum(frag[c]) / len(frag[c]):.1f}%' if frag.get(c) else '—'])
# News: length over all items of llm-syntax's 2025 profiles; fragments over our parsed news sentences (up to 65 words).
NEWS_TSDB = Path('/mnt/kesha/llm-syntax-data/tsdb/2025')
NEWS_MEAS = Path('/mnt/kesha/llm-syntax-data/tsdb/2025-tiered/merged/measures')
for m in NEWS_M:
    d = m.replace('Qwen14B', 'Quen14B')
    L = [len(r['i-input'].split()) for r in _itsdb.TestSuite(NEWS_TSDB / d)['item']]
    fr = [r['n_clauses'] == '0' for r in csv.DictReader(open(NEWS_MEAS / f'{d}.tsv'), delimiter='\t') if r['parsed'] == '1']
    length_rows.append([f'{NEWS_LABEL[m]} (news)', f'{st.mean(L):.1f}', f'{100 * sum(n <= 15 for n in L) / len(L):.0f}%',
                        f'{100 * sum(fr) / len(fr):.1f}%'])
len_tbl = table(['Source', 'Mean words per sentence', 'Sentences of 1–15 words', 'Parsed sentences without a clause'],
                length_rows)

# claims table
claims = table(['Finding in the news paper (2025 models)', 'In the novels (2026 models)', 'Status'], [
    ['Humans are more diverse in constructions than all LLMs',
     'Yes, for all four models, with gaps of the same order as in news', '<span class="ok">replicates</span>'],
    ['2025 LLMs are lexically the least diverse, below humans',
     'All four models are lexically less diverse than the human novels; the gaps are similar to news, except Gemini’s, which is larger than any news model’s', '<span class="ok">replicates</span>'],
    ['LLMs prefer adjective + noun, participial subordinate clauses and following scopal adjuncts',
     'Gemini strongly, all three; Mistral the participial clauses and scopal adjuncts but not adjective + noun; Claude and GPT-6 none of them (about as often as, or less than, the human texts)', '<span class="part">two models of four</span>'],
    ['Humans prefer proper names and quantified bare NPs; LLMs avoid names',
     'Yes: all four models use fewer proper-name constructions and fewer quantified bare NPs than the human texts', '<span class="ok">replicates</span>'],
    ['LLMs avoid measures and numbers (“avoid specifics”)',
     'No: Claude, GPT-6 and Mistral use more measure NPs than the human texts, and GPT-6 more number determiners; only Gemini uses fewer of both',
     '<span class="no">does not replicate</span>'],
    ['Humans write more fragments (about 5× in news)',
     'Yes, but by far less: about 2.5–3.5× more clause-less sentences in the human novels than in Claude, Gemini and GPT-6, and only slightly more than in Mistral. Measured the same way on our news parses, the gap in news is larger than the paper’s: 10–23×', '<span class="ok">replicates</span>'],
    ['2025 LLMs write longer sentences, with far fewer short ones',
     'Claude and Mistral: longer; Gemini: similar; GPT-6: shorter, with more short sentences than the human texts',
     '<span class="part">model-dependent</span>'],
    ['GPT-4o uses very few dashes, semicolons and quotations',
     'GPT-6 Sol and Claude use almost no dashes, Gemini few, Mistral more but still fewer than the human texts; all models use fewer semicolons; quotation marks are only somewhat rarer than in the human texts (the novels have dialogue)',
     '<span class="part">dashes and semicolons replicate</span>'],
], num_from=99)

html = f"""<title>News vs Novels: LLM Syntax</title>
<meta name="claude:viewport-fit-sides" content="cover">
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Source+Serif+4:opsz,wght@8..60,400;8..60,600&family=IBM+Plex+Sans:wght@400;500;600&display=swap">
<style>
/* Layout: one reading column; paired tables side by side where wide enough. */
:root {{
  --bg: #f8f7f3; --surface: #ffffff; --fg: #1d1c1a; --muted: #5f5d58; --rule: #dedbd2; --accent: #2a78d6;
  --warn-bg: #fff6e5; --warn-rule: #e3b04b; --note-bg: #eef4fc; --note-rule: #86b6ef;
  --ok: #0a7a3a; --part: #a35c00; --no: #b3261e;
  --display: "Source Serif 4", Georgia, serif; --body: "IBM Plex Sans", system-ui, sans-serif;
}}
@media (prefers-color-scheme: dark) {{ :root:not([data-theme="light"]) {{
  --bg: #171716; --surface: #1f1f1d; --fg: #edece6; --muted: #aaa89f; --rule: #36352f; --accent: #6da7ec;
  --warn-bg: #2a2416; --warn-rule: #a8822e; --note-bg: #182230; --note-rule: #256abf;
  --ok: #5ccf8a; --part: #f0a94b; --no: #f08a82; color-scheme: dark }} }}
:root[data-theme="dark"] {{
  --bg: #171716; --surface: #1f1f1d; --fg: #edece6; --muted: #aaa89f; --rule: #36352f; --accent: #6da7ec;
  --warn-bg: #2a2416; --warn-rule: #a8822e; --note-bg: #182230; --note-rule: #256abf;
  --ok: #5ccf8a; --part: #f0a94b; --no: #f08a82; color-scheme: dark }}
body {{ background: var(--bg); color: var(--fg); font: 15px/1.6 var(--body);
  padding-left: max(16px, env(safe-area-inset-left, 0px)); padding-right: max(16px, env(safe-area-inset-right, 0px));
  padding-block: 32px 64px; }}
main {{ max-width: 1000px; margin: 0 auto; display: grid; gap: 44px; }}
header {{ display: grid; gap: 8px; }}
h1 {{ font: 600 clamp(28px, 4vw, 38px)/1.15 var(--display); margin: 0; text-wrap: balance; }}
h2 {{ font: 600 23px/1.25 var(--display); margin: 0; }}
h3 {{ font: 600 16px/1.3 var(--body); margin: 0; }}
h4 {{ font: 600 13px/1.3 var(--body); margin: 0 0 6px; color: var(--muted); }}
section {{ display: grid; gap: 16px; min-width: 0; }}
p {{ margin: 0; max-width: 74ch; }}
.meta {{ color: var(--muted); font-size: 13.5px; }}
a {{ color: var(--accent); }}
.callout {{ background: var(--warn-bg); border: 1px solid var(--warn-rule); border-left-width: 4px; border-radius: 6px;
  padding: 16px 18px; display: grid; gap: 8px; }}
.callout ul, .summary ul {{ margin: 0; padding-left: 20px; display: grid; gap: 6px; max-width: 76ch; }}
.summary {{ background: var(--note-bg); border-left: 4px solid var(--note-rule); border-radius: 6px; padding: 14px 18px;
  display: grid; gap: 8px; }}
.tw {{ overflow-x: auto; border: 1px solid var(--rule); border-radius: 6px; background: var(--surface); }}
table {{ border-collapse: collapse; width: 100%; font-size: 13.5px; font-variant-numeric: tabular-nums; }}
th, td {{ padding: 7px 12px; text-align: left; border-bottom: 1px solid var(--rule); vertical-align: top; }}
th {{ font-weight: 600; font-size: 12px; color: var(--muted); background: var(--bg); }}
td.n, th.n {{ text-align: right; white-space: nowrap; }}
tbody tr:last-child td {{ border-bottom: 0; }}
.ok {{ color: var(--ok); font-weight: 600; white-space: nowrap; }}
.part {{ color: var(--part); font-weight: 600; white-space: nowrap; }}
.no {{ color: var(--no); font-weight: 600; white-space: nowrap; }}
.pair {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(320px, 1fr)); gap: 18px; }}
.pair > div {{ min-width: 0; }}
.note {{ font-size: 13px; color: var(--muted); max-width: 76ch; }}
code {{ font-size: 13px; }}
figure {{ margin: 0; display: grid; gap: 10px; min-width: 0; }}
figcaption p {{ font-size: 14px; color: var(--muted); }}
.img {{ background: #ffffff; border: 1px solid var(--rule); border-radius: 6px; padding: 8px; overflow-x: auto; }}
.img img {{ display: block; width: 100%; height: auto; min-width: 520px; }}
</style>

<main>
<header>
  <h1>News vs novels: do the llm-syntax findings carry over?</h1>
  <p class="meta">{STAMP} · compares this corpus with Gude et al., <a href="{PAPER}"><i>More aligned, less diverse?</i></a> (ACL 2026) · literary results: <a href="{TEST_PAGE}">coverage and first results</a></p>
</header>

<section class="callout">
  <h2>What is being compared, and how far to trust it</h2>
  <ul>
    <li><strong>News:</strong> llm-syntax’s 2025 texts: NYT lead paragraphs (Feb–May 2025) and six 2025 instruction-tuned models
      (Qwen 2.5 14B/32B/72B, Llama 3.3 70B, Mistral 7B v0.3, GPT-4o) prompted with a headline and the first three words,
      re-parsed here exactly as the novels were: same grammar, ACE version and memory tiers, all sentences of up to 65 words.</li>
    <li><strong>Novels:</strong> this corpus, final data up to 65 words: the equal-size sample of the <a href="{TEST_PAGE}">literary results page</a> (matched excerpts,
      all 298 matched excerpts, {EQN:,} sentences per source, all sentences of up to 65 words, after all memory retries), human authors vs Claude Sonnet 5.5, Gemini 3.1 Pro,
      GPT-6 Sol and Mistral Large 4.</li>
    <li>Both are ERG parses, compared with the same methods here: punctuation excluded, the LLM rate of a type is the mean over
      the models, and diversity is computed at one common sample size for every source.</li>
    <li>The two corpora still differ in genre, prompts and model generation, so agreements are more telling than disagreements.
      The parses no longer differ: both genres use the same grammar, parser, settings and counting.</li>
  </ul>
</section>

<section>
  <h2>News parsed with this project’s setup</h2>
  <p>The news corpus was re-parsed with the same grammar, ACE version and memory tiers as the novels, so that the two
    genres are compared on identical parses. The first pass (16 GB of memory, 120 s per sentence, sentences of up
    to 45 words) and its retry at 28 GB and 300 s are complete for both; the first table compares them. The first run of the sentences of 46–60 words (28 GB, 300 s) and the sentences of 61–65 words (run directly at the largest
    memory setting) are also complete for both; the second and third tables compare them. Both shorter lengths have also had their retries at 60 GB and
    600 s and at 120 GB and 1,800 s in both genres (last two columns of the first and second tables), so the news has had the
    same memory tiers as the novels. All comparisons on this page use these parses. Switching to them from llm-syntax’s own news
    parses changed no finding: the diversity rankings, the correlations and the shared and reversed constructions are practically the same.</p>
  {fp_tbl}
  <h3>Sentences of 46–60 words, first run at 28 GB and 300 s, then retried at 60 GB and 600 s and at 120 GB and 1,800 s, in both genres</h3>
  {l60_tbl}
  <h3>Sentences of 61–65 words, at the largest memory setting (120 GB, 1,800 s) in both genres</h3>
  {l65_tbl}
  <p class="note">News sentences of this length are few, and more than half of them are NYT’s; the model rows are too small to show separately.</p>
  <div class="summary"><h3>What it shows</h3><ul>
    <li>The grammar covers the news text at least as well as the novels. Every news model is covered about as well as GPT-6 Sol,
      the best-covered novel model, and the news models differ little from one another.</li>
    <li>In both genres the human texts are covered least, but for different reasons. The human novels mostly get no analysis
      at all: the grammar lacks rules or words for them. The NYT text fails as often for lack of memory or time as for lack of an
      analysis: dense news sentences, probably those with long names, titles and numbers, build very large charts. The 28 GB retry rescues about half of these, in both genres, and the NYT text gains the most from it, though it
      stays below the models. The 60 GB retry rescues more of what is left in news than in the novels, and again the NYT text gains most; the human novels barely move, because what they still lack is mostly an analysis, not memory. The final 120 GB retry adds only a little more in either genre and changes no order.</li>
    <li>The longer sentences point the same way. At 46–60 words the two genres are covered about equally, but a missing analysis is far rarer in
      news, which instead runs out of memory somewhat more often. The 60 GB retry analyzes about half of those memory and time failures in both genres, and because more of the news failures are of that kind, news pulls ahead of the novels after it; the NYT text gains most and ends above the human novels. The final 120 GB retry rescues a similar share of what is
      still left in both genres, so it keeps that order and narrows no gap. At 61–65 words, though news has few such sentences, news sentences run
      out of memory far more often than novel sentences, and the NYT sentences most of all; lack of an analysis is rarer in
      news than in the novels. At these lengths, news sentences are mainly harder on the parser’s memory than on its grammar.</li>
  </ul></div>
</section>

<section>
  <h2>The paper’s findings, checked against the novels</h2>
  {claims}
</section>

<section>
  <h2>Diversity at the same sample size</h2>
  <h3>Constructions</h3>
  {div_table('Constructions')}
  <h3>Lexical types</h3>
  {div_table('Lexical types')}
  <div class="summary"><h3>What it shows</h3><ul>
    <li>The paper’s headline result carries over to fiction and to a newer generation of models: every LLM is less diverse
      than the human texts, in constructions and in lexical types, and the gaps are of the same order in both genres.</li>
    <li>GPT-6 Sol has the largest construction gap in the novels; in news, GPT-4o has the second largest, after Llama 3.3 70B.
      Mistral Large 4 comes closest to the human novels in constructions, Claude in lexical types.
      Lexically, the most repetitive model is GPT-4o in news and Gemini in the novels.</li>
    <li>At the same sample size the human novels are lexically far more varied than the human news text, while their
      construction diversity is about the same: the genre difference lies mostly in vocabulary.</li>
  </ul></div>
</section>

<section>
  <h2>Do LLMs deviate from humans in the same constructions?</h2>
  <h3>Constructions</h3>
  {scatter.figure_html('cmp-constr', 'Each point is a construction: its LLM-vs-human log₂ ratio in news (horizontal) and in the novels (vertical; mean of the four models). Points in the shaded quadrants deviate in the same direction in both genres. Only the most extreme points are labeled; hover any point for its name, click it to see each novel model.', scatter.spec(CMP / 'compare-constr.tsv', SOURCES, 'constr'))}
  <h3>Lexical types</h3>
  {scatter.figure_html('cmp-lextype', 'The same for lexical types.', scatter.spec(CMP / 'compare-lextype.tsv', SOURCES, 'lextype'))}
  <h3>Agreement between the two genres (Spearman ρ of the log₂ ratios)</h3>
  {corr_tbl}
  <div class="summary"><h3>What it shows</h3><ul>
    <li>The agreement is partial, and it comes from particular models. For constructions it comes from Gemini alone, and the
      overall correlation is weak; for lexical types it comes from Gemini and Mistral Large 4. Claude’s and GPT-6’s deviations
      from the human texts are unrelated to those of the 2025 news models.</li>
    <li>Shared across genres: LLMs use fewer proper-name constructions (<code>np-hdn_nme-cpd_c</code>, <code>hdn_bnp-pn_c</code>),
      fewer quantified bare NPs (<code>hdn_bnp-qnt_c</code>), fewer noun compounds (<code>np-hdn_cpd_c</code>) and, except
      Claude, fewer complementizer clauses (<code>mrk-nh_cl_c</code>); they use more
      reduced and comma-set-off relative clauses (<code>vp_rc-redrel_c</code>, <code>hdn-aj_rc-pr_c</code>) and, with Gemini
      and Mistral, more participial clauses and comma-set-off adjuncts.</li>
    <li>Reversed: the news models avoid measures and numbers (<code>num-n_mnp_c</code>, <code>num_det_c</code>) and appositions,
      but in the novels GPT-6 uses more measure NPs and number determiners than the human authors (Claude and Mistral
      more measure NPs), and Gemini and Mistral use more appositions. The paper’s “LLMs avoid specifics” holds for names, not for numbers, in fiction.</li>
  </ul></div>
</section>

<section>
  <h2>Punctuation, sentence length and fragments</h2>
  {pun_tbl}
  <p class="note">The human novels’ dash rate includes the Gutenberg convention of writing a dash as two hyphens, which the
    corpus preparation normalized to an em dash.</p>
  {len_tbl}
  <p class="note">Sentence length and short sentences are over the whole corpus; fragments (parsed sentences with no clause) are
    over the equal-size sample for the novels and over all parsed sentences of up to 65 words for the news, from this project’s parses in both.</p>
  <div class="summary"><h3>What it shows</h3><ul>
    <li>The paper’s GPT-4o observation holds for GPT-6 Sol: it uses almost no dashes, and neither does Claude; Gemini uses few,
      and Mistral more, though still fewer than the human texts. Every model uses fewer semicolons. Quotation marks largely do
      not replicate, because the novel-writing models produce dialogue.</li>
    <li>Humans write more fragments than every model in both genres, but the gap is far wider in news, where the models almost never write a sentence without a clause; in the novels, Mistral comes close to the human authors.</li>
    <li>In news, every model writes longer sentences than the NYT text and very few short ones, as the paper found. In the novels sentence length is model-dependent: Claude and Mistral write longer sentences than the human texts,
      but GPT-6 Sol writes shorter ones.</li>
  </ul></div>
</section>
</main>
{scatter.ASSETS}
"""
(OUT / 'index.html').write_text(html)
print(OUT / 'index.html', len(html))
