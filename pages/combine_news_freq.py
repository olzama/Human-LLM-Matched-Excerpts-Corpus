"""Combine per-source count_types.py outputs for the merged news into one llm-syntax-format
frequencies.json ({phenomenon: {source: {type: count}}}); the source dir 'Quen14B' is renamed Qwen14B."""
import json, sys
from pathlib import Path
root = Path(sys.argv[1]); out = {}
for d in sorted(p for p in root.iterdir() if p.is_dir()):
    f = json.load(open(d / 'frequencies.json'))
    src = d.name.replace('Quen14B', 'Qwen14B')
    for ph, by in f.items():
        assert list(by) == ['unknown'], (d, list(by))
        out.setdefault(ph, {})[src] = by['unknown']
json.dump(out, open(root / 'frequencies-2025-ours.json', 'w'))
print({ph: {s: sum(c.values()) for s, c in v.items()} for ph, v in out.items()}['constr'])
