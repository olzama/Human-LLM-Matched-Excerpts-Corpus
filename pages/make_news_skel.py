"""Item-only skeleton profiles for the 2025 news corpus, by length band (short <=45, long-46-60, long-61-65; over 65 not parsed),
split into chunks of N items: <out>/<band>/<source>/<source>-<k>.
Items keep their original i-id, i-input and i-length, so results map back to the original profiles."""
import sys, collections
from pathlib import Path
from delphin import itsdb, tsdb
src_root, out, N = Path(sys.argv[1]), Path(sys.argv[2]), int(sys.argv[3])
for p in sorted(src_root.iterdir()):
    if not (p/'relations').exists(): continue
    schema = tsdb.read_schema(p)
    names = [f.name for f in schema['item']]
    rows = list(itsdb.TestSuite(p)['item'])
    agree = sum(int(r['i-length']) == len(r['i-input'].split()) for r in rows)
    for band, lo, hi in (('short', 1, 45), ('long-46-60', 46, 60), ('long-61-65', 61, 65)):
        sel = [r for r in rows if lo <= int(r['i-length']) <= hi]
        for k in range(0, len(sel), N):
            dst = out / band / p.name / f'{p.name}-{k//N:03d}'
            dst.mkdir(parents=True, exist_ok=True)
            tsdb.initialize_database(dst, schema, files=True)
            tsdb.write(dst, 'item', [tuple(r[n] for n in names) for r in sel[k:k+N]], fields=schema['item'])
    L = collections.Counter('<=45' if r['i-length'] <= 45 else '46-60' if r['i-length'] <= 60 else '61-65' if r['i-length'] <= 65 else '>65' for r in rows)
    print(p.name, len(rows), 'items; i-length = whitespace words for', f'{100*agree/len(rows):.1f}%', dict(L))
