"""Item-only skeletons holding every sentence attempted so far (status not 'not-attempted:*')."""
import csv, sys
from pathlib import Path
sys.path.insert(0, '/mnt/kesha/lenka-fork/scripts')
from parse_tiered import read_rows
from delphin import tsdb
status, skel, out = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3])
keep_ids = {}
for r in csv.DictReader(open(status), delimiter='\t'):
    if not r['status'].startswith('not-attempted'):
        keep_ids.setdefault((r['corpus'], r['excerpt_id']), set()).add(int(r['i-id']))
n = 0
for (c, e), ids in sorted(keep_ids.items()):
    src, dst = skel / c / e, out / c / e
    schema = tsdb.read_schema(src)
    rows = [r for r in read_rows(src, 'item') if int(r[0]) in ids]
    dst.parent.mkdir(parents=True, exist_ok=True)
    tsdb.initialize_database(dst, schema, files=True)
    tsdb.write(dst, 'item', rows, fields=schema['item'])
    n += len(rows)
print(len(keep_ids), 'profiles', n, 'items')
