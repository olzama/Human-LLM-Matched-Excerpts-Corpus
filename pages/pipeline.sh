#!/bin/bash
# Rerun the literary analysis on merged-sofar (all tiers merged; final for sentences of up to 65 words).
set -e
cd /mnt/kesha/lenka-fork
C=/mnt/kesha/Human-LLM-Matched-Excerpts-Corpus
O=$C/analysis-test; E=$O/eq; P=$C/profiles/merged-sofar; I=$C/data/items
python3 analysis/count_types.py --profiles $P --complete-only --out $O/counts > $O/count.log 2>&1
python3 analysis/sentence_measures.py --profiles $P --complete-only --out $O/sentences-finite-one.tsv > $O/measures.log 2>&1
python3 analysis/plot_distributions.py --counts $O/counts/counts-by-excerpt.jsonl --sentences $O/sentences-finite-one.tsv --items $I \
  --out $O/plots --scope "All sentences of up to 65 words, after all memory retries"
python3 analysis/equalize.py --counts $O/counts/counts-by-excerpt.jsonl --sentences $O/sentences-finite-one.tsv --out $E
S=$(python3 -c "import json;d=json.load(open('$E/equalize.json'));print(f\"Equal-size sample: {d['matched_excerpts']} matched excerpts and {d['sentences_per_subcorpus']:,} sentences per source, sentences of up to 65 words\")")
echo "$S"
EC=$E/counts-by-excerpt.jsonl; ES=$E/sentences.tsv
python3 analysis/plot_distributions.py --counts $EC --sentences $ES --items $I --out $E/plots --scope "$S"
python3 analysis/plot_distributions.py --counts $EC --sentences $ES --items $I --out $E/plots-xpunct --scope "$S" --punct xpunct
python3 analysis/model_differences.py $EC --out $E/diff --reps 500 --min-tokens 200 --scope "$S"
python3 analysis/model_differences.py $EC --out $E/diff --reps 500 --min-tokens 200 --scope "$S" --punct xpunct
python3 analysis/mal.py --sentences $ES --out $E/mal --scope "$S" --min-sentences 15 > $E/mal.log 2>&1
python3 analysis/diversity_equal.py $EC --out $E/diversity --split-punct --reps 1000 --scope "$S"
python3 analysis/diversity_contrib.py $EC --out $E/contrib --scope "$S"
python3 analysis/compare_llm_syntax.py --news /mnt/kesha/llm-syntax-data/tsdb/2025-tiered/merged/counts/frequencies-2025-ours.json --literary $EC --out $O/compare > $O/compare.log 2>&1
echo PIPELINE DONE
