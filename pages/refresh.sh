set -e
cd /mnt/kesha/Human-LLM-Matched-Excerpts-Corpus
# All novel tiers are final and on kesha (profiles/results/); the remote copies were deleted on 23 Nov.
SP=$(cd "$(dirname "$0")" && pwd)
python3 /mnt/kesha/lenka-fork/scripts/parse_tiered.py track --skeletons profiles/skeletons --tiers short16-kesha=profiles/results/short-16g-kesha short16-mortimer=profiles/results/short-16g-mortimer short28-flash=profiles/results/short-28g-flash short28-mortimer=profiles/results/short-28g-mortimer long28-flash=profiles/results/long-46-60-28g-flash retry60-flash=profiles/results/retry-60g-flash retry60-mortimer=profiles/results/retry-60g-mortimer long60-flash=profiles/results/long-46-60-60g-flash short120-mortimer=profiles/results/short-120g-mortimer long120-mafalda=profiles/results/long-61-65-120g-mafalda long46-120=profiles/results/long-46-60-120g --out analysis-test/sentence-status.tsv
cd profiles
# Build into merged-sofar.tmp, then swap in by rename, so readers of merged-sofar (e.g. Orca) never see a half-written tree.
rm -rf skel-sofar merged-sofar.tmp merged-sofar.tmp-provenance.tsv merged-sofar.old
python3 $SP/make_attempted_skel.py ../analysis-test/sentence-status.tsv skeletons skel-sofar
python3 /mnt/kesha/lenka-fork/scripts/parse_tiered.py merge --skeletons skel-sofar --tiers results/short-16g-kesha results/short-16g-mortimer results/short-28g-flash results/short-28g-mortimer results/long-46-60-28g-flash results/retry-60g-flash results/retry-60g-mortimer results/long-46-60-60g-flash results/short-120g-mortimer results/long-61-65-120g-mafalda results/long-46-60-120g --dst merged-sofar.tmp --provenance merged-sofar.tmp-provenance.tsv 2>&1 | tail -3
cut -f5 merged-sofar.tmp-provenance.tsv | sort | uniq -c
rm -f merged-sofar.COMPLETE
mv merged-sofar merged-sofar.old && mv merged-sofar.tmp merged-sofar && mv merged-sofar.tmp-provenance.tsv merged-sofar-provenance.tsv && rm -rf merged-sofar.old
date -Iseconds > merged-sofar.COMPLETE
cd ..
bash $SP/pipeline.sh
