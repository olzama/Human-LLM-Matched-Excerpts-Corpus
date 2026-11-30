# Result pages

Builders for the two result pages:

- **Literary Corpus Results**: `build_test_plots.py`, then `build_overview.py`. They write `test-plots/` and `results-page/`.
- **News vs Novels**: `build_compare.py`. It writes `llm-syntax-compare/`.

The `refresh.sh` script runs the whole chain after new parses land:
1. It runs `parse_tiered.py track` and rebuilds `profiles/merged-sofar`. It builds the merged set in a temporary directory and swaps it in, so readers never see a half-written tree.
2. It runs `pipeline.sh`, the analysis scripts in `analysis/`.
3. Run the three builders afterwards.

Inputs the builders expect next to them:

- `corpus/`: unzip `../llm_dataset_LL.zip` here.
- `thesis/`: Lenka's thesis text, used for the Menzerath–Altmann comparison. It is not in the repository.
- `firstpass.tsv`, `news28.tsv`, `news60.tsv`, `news120.tsv`, `news4660.tsv`, `news4660-60g.tsv`, `news4660-120g.tsv`: per-source outcome counts of the news tiers, parsed with this project's setup. They feed the coverage tables of the news section.
- `combine_news_freq.py`: combines the per-source `count_types.py` outputs of the merged news (`/mnt/kesha/llm-syntax-data/tsdb/2025-tiered/merged/counts`) into `frequencies-2025-ours.json`, the news input of `compare_llm_syntax.py` and of the page.
- `erg-glosses.json`, `lengths.json`, `pilot_*.json`: small lookup tables.

The two pages link to each other through `RESULTS_PAGE_URL` and `COMPARE_PAGE_URL` (environment variables; the published links are not stored here).

Paths to the corpus checkout (`/mnt/kesha/...`) are set at the top of each script.
