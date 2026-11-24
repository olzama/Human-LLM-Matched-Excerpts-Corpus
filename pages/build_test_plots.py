"""Build the test-plots page from analysis-test outputs (full data for progress,
equal-size sample for analyses)."""
import csv
import json
import re
import shutil
import dotplots
from collections import Counter, defaultdict
from pathlib import Path

SRC = Path('/mnt/kesha/Human-LLM-Matched-Excerpts-Corpus/analysis-test')
EQ = SRC / 'eq'
OUT = Path(__file__).parent / 'test-plots'
SOURCES = {k: v for k, v in json.load(open('/mnt/kesha/lenka-fork/analysis/sources.json')).items()
           if not k.startswith('_')}
ORDER = ['human', 'claude_sonnet_5_5', 'gemini_3_1_pro', 'gpt_6_sol', 'mistral_large_4']
OVERVIEW = __import__('os').environ.get('RESULTS_PAGE_URL', '#')
STAMP = '23 November 2026, 10:30'
EQINFO = json.load(open(EQ / 'equalize.json'))

if (OUT / 'img').exists():
    shutil.rmtree(OUT / 'img')
(OUT / 'img').mkdir(parents=True)
IMGS = {  # published name -> source file
    'processing-by-work.png': SRC / 'plots' / 'processing-by-work.png',
    'excerpt-map-constr-xpunct.png': EQ / 'diff' / 'excerpt-map-constr_xpunct.png',
    'diversity-constr-xpunct.png': EQ / 'diversity' / 'diversity-equal-constr_xpunct.png',
    'diversity-lextype-xpunct.png': EQ / 'diversity' / 'diversity-equal-lextype_xpunct.png',
    'diversity-constr-punct.png': EQ / 'diversity' / 'diversity-equal-constr_punct.png',
    'profile-constr-xpunct.png': EQ / 'diversity' / 'diversity-profile-constr_xpunct.png',
    'profile-lextype-xpunct.png': EQ / 'diversity' / 'diversity-profile-lextype_xpunct.png',
    'contrib-constr-xpunct.png': EQ / 'contrib' / 'diversity-contrib-constr_xpunct.png',
    'syllables-per-word.png': EQ / 'plots' / 'syllables-per-word.png',
    'mal-rho-by-level.png': EQ / 'mal' / 'mal-rho-by-level.png',
    'mal-grouped-sentence-clause.png': EQ / 'mal' / 'mal-grouped-sentence-clause.png',
    'clauses-per-sentence.png': EQ / 'plots' / 'clauses-per-sentence.png',
}
for name, src in IMGS.items():
    shutil.copy(src, OUT / 'img' / name)

num = lambda n: f'{n:,}'


def table(head, rows, foot=None, num_from=1):
    cell = lambda i, x, t: f'<{t}{" class=n" if i >= num_from else ""}>{x}</{t}>'
    h = ''.join(cell(i, x, 'th') for i, x in enumerate(head))
    b = ''.join('<tr>' + ''.join(cell(i, x, 'td') for i, x in enumerate(r)) + '</tr>' for r in rows)
    f = ('<tfoot><tr>' + ''.join(cell(i, x, 'td') for i, x in enumerate(foot)) + '</tr></tfoot>') if foot else ''
    return f'<div class="tw"><table><thead><tr>{h}</tr></thead><tbody>{b}</tbody>{f}</table></div>'


def md_table(path, num_from=2):
    """Render the first Markdown table in a file as HTML."""
    lines = [l for l in open(path) if l.startswith('|')]
    rows = [[c.strip() for c in l.strip().strip('|').split('|')] for l in lines if not set(l) <= set('|-: \n')]
    return table(rows[0], rows[1:], num_from=num_from)


# processing table (full data)
proc_rows, sums = [], Counter()
for line in open(SRC / 'plots' / 'processing.md'):
    m = re.match(r'\| ([^|]+) \| (\d+)/(\d+) \| ([\d,]+) \| ([\d,]+) \| ([\d,]+) \|', line)
    if m:
        lab, d, t, _, parsed, allsent = m.groups()
        ti = lambda x: int(x.replace(',', ''))
        proc_rows.append([lab, f'{d} / {t}', num(ti(parsed)), num(ti(allsent)), f'{100 * ti(parsed) / ti(allsent):.0f}%'])
        sums['d'] += int(d); sums['t'] += int(t); sums['p'] += ti(parsed); sums['a'] += ti(allsent)
proc_tbl = table(['Source', 'Excerpts complete', 'Sentences parsed', 'All sentences', 'Share parsed'], proc_rows,
                 foot=['All', f"{sums['d']} / {sums['t']}", num(sums['p']), num(sums['a']), f"{100 * sums['p'] / sums['a']:.0f}%"])

# status table (full data)
st_cols = [('parsed', 'Parsed'), ('no-analysis', 'No analysis'), ('oom', 'Out of memory'), ('timeout', 'Timeout'),
           ('crash', 'Crash'), ('not-attempted:pending', 'Not yet attempted'), ('not-attempted:over-limit', 'Over 65 words')]
agg = defaultdict(Counter)
for r in csv.DictReader(open(SRC / 'sentence-status-summary.tsv'), delimiter='\t'):
    for k, _ in st_cols:
        agg[r['corpus']][k] += int(r[k])
    agg[r['corpus']]['oom'] += int(r['oom+timeout'])
    agg[r['corpus']]['total'] += int(r['total'])
st_tbl = table(['Source'] + [l for _, l in st_cols] + ['All sentences'],
               [[SOURCES[c]['label']] + [num(agg[c][k]) for k, _ in st_cols] + [num(agg[c]['total'])] for c in ORDER],
               foot=['All'] + [num(sum(agg[c][k] for c in ORDER)) for k, _ in st_cols] + [num(sum(agg[c]['total'] for c in ORDER))])

mal_tbl = md_table(EQ / 'mal' / 'mal-summary.md', num_from=2)


def fig(name, title, caption):
    return f'''<figure id="{name[:-4]}">
  <figcaption><h3>{title}</h3><p>{caption}</p></figcaption>
  <div class="img"><img src="img/{name}" alt="{title}" loading="lazy"></div>
</figure>'''


def summary(points):
    return '<div class="summary"><h3>What it shows</h3><ul>' + ''.join(f'<li>{p}</li>' for p in points) + '</ul></div>'


n_exc, n_sent = EQINFO['matched_excerpts'], EQINFO['sentences_per_subcorpus']

tt = EQINFO['type_tokens_per_subcorpus']

html = f"""<title>Parsing Test Plots</title>
<meta name="claude:viewport-fit-sides" content="cover">
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Source+Serif+4:opsz,wght@8..60,400;8..60,600&family=IBM+Plex+Sans:wght@400;500;600&display=swap">
<style>
/* Layout: one reading column; figures run full column width on a white card so the
   white-background plots read well in both themes. */
:root {{
  --bg: #f8f7f3; --surface: #ffffff; --fg: #1d1c1a; --muted: #5f5d58; --rule: #dedbd2;
  --accent: #2a78d6; --warn-bg: #fff6e5; --warn-rule: #e3b04b; --note-bg: #eef4fc; --note-rule: #86b6ef;
  --display: "Source Serif 4", Georgia, serif; --body: "IBM Plex Sans", system-ui, sans-serif;
}}
@media (prefers-color-scheme: dark) {{ :root:not([data-theme="light"]) {{
  --bg: #171716; --surface: #1f1f1d; --fg: #edece6; --muted: #aaa89f; --rule: #36352f;
  --accent: #6da7ec; --warn-bg: #2a2416; --warn-rule: #a8822e; --note-bg: #182230; --note-rule: #256abf;
  color-scheme: dark }} }}
:root[data-theme="dark"] {{
  --bg: #171716; --surface: #1f1f1d; --fg: #edece6; --muted: #aaa89f; --rule: #36352f;
  --accent: #6da7ec; --warn-bg: #2a2416; --warn-rule: #a8822e; --note-bg: #182230; --note-rule: #256abf;
  color-scheme: dark }}
body {{ background: var(--bg); color: var(--fg); font: 15px/1.6 var(--body);
  padding-left: max(16px, env(safe-area-inset-left, 0px)); padding-right: max(16px, env(safe-area-inset-right, 0px));
  padding-block: 32px 64px; }}
main {{ max-width: 980px; margin: 0 auto; display: grid; gap: 44px; }}
header {{ display: grid; gap: 8px; }}
h1 {{ font: 600 clamp(28px, 4vw, 38px)/1.15 var(--display); margin: 0; text-wrap: balance; }}
h2 {{ font: 600 23px/1.25 var(--display); margin: 0; }}
h3 {{ font: 600 16px/1.3 var(--body); margin: 0; }}
section {{ display: grid; gap: 16px; min-width: 0; }}
p {{ margin: 0; max-width: 72ch; }}
.meta {{ color: var(--muted); font-size: 13.5px; }}
a {{ color: var(--accent); }}
.callout {{ background: var(--warn-bg); border: 1px solid var(--warn-rule); border-left-width: 4px;
  border-radius: 6px; padding: 16px 18px; display: grid; gap: 8px; }}
.callout ul, .summary ul {{ margin: 0; padding-left: 20px; display: grid; gap: 6px; max-width: 74ch; }}
.summary {{ background: var(--note-bg); border-left: 4px solid var(--note-rule); border-radius: 6px;
  padding: 14px 18px; display: grid; gap: 8px; }}
.tw {{ overflow-x: auto; border: 1px solid var(--rule); border-radius: 6px; background: var(--surface); }}
table {{ border-collapse: collapse; width: 100%; font-size: 13.5px; font-variant-numeric: tabular-nums; }}
th, td {{ padding: 7px 12px; text-align: left; border-bottom: 1px solid var(--rule); white-space: nowrap; }}
th {{ font-weight: 600; font-size: 12px; color: var(--muted); background: var(--bg); }}
td.n, th.n {{ text-align: right; }}
tbody tr:last-child td {{ border-bottom: 0; }}
tfoot td {{ font-weight: 600; border-top: 1px solid var(--fg); }}
.note {{ font-size: 13px; color: var(--muted); max-width: 74ch; }}
code {{ font-size: 13px; }}
figure {{ margin: 0; display: grid; gap: 10px; min-width: 0; }}
figcaption {{ display: grid; gap: 4px; }}
figcaption p {{ font-size: 14px; color: var(--muted); }}
.img {{ background: #ffffff; border: 1px solid var(--rule); border-radius: 6px; padding: 8px; overflow-x: auto; }}
.img img {{ display: block; width: 100%; height: auto; min-width: 560px; }}
nav ul {{ margin: 0; padding-left: 20px; columns: 2; font-size: 14px; }}
@media (max-width: 600px) {{ nav ul {{ columns: 1; }} }}
</style>

<main>
<header>
  <h1>Parsing test plots</h1>
  <p class="meta">{STAMP} · related: <a href="{OVERVIEW}">corpus overview</a></p>
</header>

<section class="callout" aria-labelledby="scope">
  <h2 id="scope">What the results rest on</h2>
  <ul>
    <li>The analyses use every sentence of up to 65 words, after all memory retries. Sentences of up to 45 words have
      been retried three times with more memory and those of 46–60 words twice, each time ending with the largest memory
      setting; sentences of 61–65 words have all been run with the largest memory setting. Sentences over 65 words are not parsed.</li>
    <li>Analyses use an equal-size sample: all {n_exc} excerpts of every source (matched by novel),
      {num(n_sent)} sentences per source drawn at random from them, and type counts thinned at random to the same total
      per source ({num(tt['constr'])} construction tokens, {num(tt['lextype'])} lexical-type tokens). No source looks more
      varied or more stable just because it has more data.</li>
    <li>Construction and lexical-type comparisons exclude punctuation, as in llm-syntax.</li>
  </ul>
</section>

<nav aria-label="Sections"><ul>
  <li><a href="#progress">How much has been processed</a></li>
  <li><a href="#constructions">Constructions</a></li>
  <li><a href="#lexical">Word classes and lexical types</a></li>
  <li><a href="#diversity">Diversity</a></li>
  <li><a href="#mal">Syllables and the Menzerath–Altmann law</a></li>
</ul></nav>

<section id="progress">
  <h2>How much has been processed</h2>
  <h3>Completed excerpts</h3>
  {proc_tbl}
  <h3>Every sentence by current status</h3>
  {st_tbl}
  <p class="note">“No analysis” means the grammar finished and found none; “out of memory” and “timeout” mean the
    parser gave up for lack of resources, and those that remain after the largest memory setting are final. Sentences over 65
    words are not parsed, by design. The status table counts excerpts still in progress as well, so it can exceed the
    first table.</p>
  {fig('processing-by-work.png', 'Processing by work', 'Share of each novel’s sentences processed, per source; each cell gives completed excerpts out of the excerpts for that novel.')}
</section>

<section id="constructions">
  <h2>Constructions</h2>
  {dotplots.figure_html('top-constr', 'The most frequent constructions', 'Share of each construction among all constructions of a source, punctuation excluded; the 25 most frequent, with up to 80 on request. The switch shows each model’s difference from the human authors in percentage points.', dotplots.top_spec(EQ / 'counts-by-excerpt.jsonl', SOURCES))}
  {dotplots.figure_html('distinctive-constr', 'Constructions on which the sources differ most', 'Each source’s rate relative to the mean of the five sources, on a log₂ scale (0 = typical, +1 = twice, −1 = half), with 95% intervals from resampling excerpts. Constructions are ranked by how much the sources disagree. The switch shows each source relative to the human authors instead.', dotplots.distinctive_spec(EQ / 'diff' / 'distinctive-constr_xpunct.tsv', SOURCES))}
  {fig('excerpt-map-constr-xpunct.png', 'Excerpts placed by their construction profile', 'Each point is an excerpt; large markers are the source centers; arrows show the constructions that separate the points most.')}
  {summary([
    'Gemini is still the most distinctive source. It stacks adjectives before nouns (<code>aj-hdn_adjn_c</code>, <i>the big old cat</i>) about three times as often as the average source, adds present-participle clauses (<code>vp_sbrd-prd-prp_c</code>, <i>Kim arrived, smiling</i>) and comma-set-off adjuncts after the head (<code>hd-aj_scp-pr_c</code>), and coordinates verb phrases and clauses less than the others. On the map its excerpts form a cloud of their own.',
    'The human texts have more imperatives (<code>hd_imp_c</code>), fragments (<i>The cat.</i>; <i>And Kim stayed.</i>), run-on clauses (<i>B arrived; C left.</i>), proper-name compounds and sentence-initial adverbs (<i>Probably B won</i>): features of dialogue-rich novels. They use fewer relative clauses introduced by a relative pronoun (<code>flr-hd_rel-fin_c</code>, <i>the man who left</i>). On the map they are pulled apart by proper names and title compounds (<i>Mr. X</i>).',
    'Claude coordinates clauses most, and Claude and GPT coordinate verb phrases most; Claude uses the fewest participial clauses. GPT uses the fewest fragments, conjunction-initial sentences and imperatives, and the most number determiners. Mistral, new in this sample, uses the most relative clauses of several kinds (<code>flr-hd_rel-fin_c</code>, <code>hdn-aj_redrel-pr_c</code>, <code>hdn-aj_rc_c</code>) and, like the human texts, more fragments than the other models. On the map Claude, GPT and Mistral overlap, with GPT closest to the human texts.',
    'Punctuation is excluded here. Including it adds a difference that is about typography, not syntax: the Gutenberg texts use dashes and single-quoted dialogue that the models rarely produce.',
  ])}
</section>

<section id="lexical">
  <h2>Word classes and lexical types</h2>
  {dotplots.figure_html('word-classes', 'Word classes', 'Lexical types grouped into word classes by their ERG prefix (nouns, verbs, pronouns, …); share of all words, punctuation included as its own class. The switch shows each model’s difference from the human authors.', dotplots.word_class_spec(EQ / 'plots' / 'word-classes.tsv', SOURCES))}
  {dotplots.figure_html('distinctive-lextype', 'Lexical types on which the sources differ most', 'Same view as for constructions, for the grammar’s lexical types (fine-grained word classes), punctuation excluded.', dotplots.distinctive_spec(EQ / 'diff' / 'distinctive-lextype_xpunct.tsv', SOURCES))}
  {summary([
    'Gemini’s word-class mix differs most: more nouns, adjectives and determiners, and far fewer pronouns. This matches its noun-phrase-heavy constructions.',
    'The human texts use the most proper names, adverbs and punctuation, and the fewest determiners and nouns. GPT uses the most verbs and the fewest adjectives and adverbs. Claude is closest to the human texts in pronouns, Claude and Mistral in adjectives; Mistral otherwise lies close to GPT.',
    'Among individual lexical types, the sources differ in pronoun and determiner choices: the human texts use <i>its</i> far less, and <i>me</i>, <i>we</i> and <i>my</i> more, while GPT uses first-person pronouns least. Relative <i>that</i> is rare in the human texts and GPT and common in Mistral; free relative <i>what</i> is rare in Gemini.',
  ])}
</section>

<section id="diversity">
  <h2>Diversity</h2>
  {fig('diversity-constr-xpunct.png', 'Diversity of constructions', 'Shannon and Simpson indices at the same number of construction tokens per source, with 95% intervals from a paired bootstrap over the matched excerpts; punctuation excluded.')}
  {fig('diversity-lextype-xpunct.png', 'Diversity of lexical types', 'The same for lexical types, punctuation excluded.')}
  {fig('diversity-constr-punct.png', 'Diversity of punctuation', 'The same for punctuation constructions only.')}
  {fig('profile-constr-xpunct.png', 'Diversity profile of constructions', 'Hill numbers: the effective number of types at order q. At q = 0 every type counts equally, however rare (richness); q = 1 is the exponential of Shannon; at q = 2 and above the most frequent types dominate (q = 2 is the inverse of Simpson’s concentration). Right: the human value divided by each model’s; 1 = equally diverse at that order. 95% intervals from the paired bootstrap; punctuation excluded.')}
  {fig('profile-lextype-xpunct.png', 'Diversity profile of lexical types', 'The same for lexical types, punctuation excluded.')}
  {fig('contrib-constr-xpunct.png', 'Which constructions make the human texts more diverse', 'Shannon’s index is a sum over types, so the human-minus-model gap splits exactly into one contribution per construction. Top: contributions summed by frequency band (bands by the mean share over all five sources). Bottom: the twelve largest contributions among constructions below 0.1% share; blue bars are constructions the human texts use more, bars in the model’s color are constructions the model uses more. 95% intervals from a paired bootstrap over excerpts; punctuation excluded.')}
  {summary([
    'At equal sample size the human texts are the most diverse source, in constructions and in lexical types, by the Shannon index. GPT is the least diverse in constructions, and Mistral the closest to the human texts. Gemini is by far the least diverse in lexical types, even though it uses more nouns and adjectives: it returns to a smaller set of lexical types more often. This fits Lenka’s finding that Gemini repeats high-frequency words.',
    'The profiles show where in the distribution the gaps lie, and the answer differs between constructions and words. For constructions, the human lead is largest at low orders and shrinks as q grows; for Gemini and Mistral it all but disappears at q = 2, and at q = 3 Gemini is even slightly more diverse than the human texts. The models use the frequent constructions about as evenly as the human authors do; what they lack is the long tail. For lexical types it is the other way round: the gap grows with q, most steeply for Gemini. The models lean on a small set of very frequent lexical types much more than the human authors do.',
    'The breakdown names the constructions in that tail. The whole construction gap comes from constructions below 1% share, and the models put more of their usage on the sixteen most frequent ones. Among the rare constructions, those that add most to the human lead are features of dialogue and loose narration: yes/no and <i>wh</i>-questions (<code>hd_yesno_c</code>, <code>flr-hd_wh-mc_c</code>), vocatives (<code>np_voc-pre_c</code>, <code>np_voc-post_c</code>), fragments (<code>vp_fin-frg_c</code>; <code>r_scp-frg_c</code>, <i>Probably.</i>), run-ons and comma splices (<code>frg-cl_runon_c</code>, <code>cl-cl_runon-cma_c</code>), and sequences of foreign words (<code>w-w_fw-seq-t_c</code>, e.g. Latin phrases). The same handful recurs for every model.',
    'Only a few rare constructions go the other way, each specific to one model: Gemini’s clause-plus-noun-phrase run-ons and passive participial clauses, Claude’s coordinated attributive adjectives, and Mistral’s lists of noun phrases without a conjunction (<i>books, tapes, films</i>).',
    'Punctuation is far more diverse in the human texts, again largely a matter of the Gutenberg typographic conventions.',
  ])}
</section>

<section id="mal">
  <h2>Syllables and the Menzerath–Altmann law</h2>
  {fig('syllables-per-word.png', 'Syllables per word', 'Share of words by number of syllables, counted with the CMU dictionary as in Lenka’s thesis; left: the grammar’s lexical items, right: the thesis’s tokens.')}
  {fig('mal-rho-by-level.png', 'Menzerath–Altmann per excerpt, at four levels', 'Spearman’s ρ per excerpt, computed with the thesis’s method (grouped means by construct length); ρ below 0 supports the law. Bars are medians.')}
  <h3>Per-level summary</h3>
  {mal_tbl}
  {fig('mal-grouped-sentence-clause.png', 'Sentence → clause, pooled', 'Mean clause length in words by sentence length in clauses, pooled over excerpts.')}
  {fig('clauses-per-sentence.png', 'Clauses per sentence', 'Finite clauses per parsed sentence (coordinated verb phrases counted as one clause).')}
  {summary([
    'Gemini uses the longest words, with the most words of three or more syllables; Mistral comes next. Claude uses the shortest words; GPT and the human texts lie in between.',
    'Sentence → word, the level tested in the thesis: as there, the law does not hold. Longer sentences do not have shorter words, in any source.',
    'Sentence → clause, the level the parses add: the decline the law predicts appears in most excerpts of every source, most consistently in Gemini and least in Claude and Mistral. Two cautions: sentences over 65 words are not parsed, so a sentence with many clauses cannot have very long clauses, which forces a small part of the decline; and with few distinct clause counts per excerpt, the grouped-means method often yields ρ of exactly −1.',
    'Clause → word: the opposite of the law; longer clauses tend to have longer words.',
    'Long sentences are now included up to 65 words. They lower the share of excerpts with a sentence → clause decline, most for Claude Sonnet 5.5, which writes the most long sentences, but also for the human texts and Mistral Large 4; Gemini and GPT, which write few long sentences, hardly change.',
  ])}
</section>
</main>
{dotplots.ASSETS}
"""
(OUT / 'index.html').write_text(html)
print(OUT / 'index.html', len(html), len(IMGS), 'images')
