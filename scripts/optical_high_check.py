"""High-contrast aggregation and verification against the historical Andor counts."""
from pathlib import Path
from collections import Counter,defaultdict
import json,csv
p=Path('phase4_final')
groups=defaultdict(Counter)
with (p/'optical_high.csv').open() as f:rows=list(csv.DictReader(f))
for r in rows:
    g=groups[r['kind']+'_'+r['stratum']]
    x={k:int(v) for k,v in list(r.items())[3:]}
    for suffix in ['flags','overwrite']:
        counts=[x[k+'_'+suffix] for k in ['axial','symmetric','two','full']]
        assert sorted(counts)==counts
        assert counts[-1]<=x['n' if suffix=='flags' else 'unsaturated']
    if r['stratum']=='low':assert x['axial_tighter']==0
    g.update(x)
for frame in set(r['frame'] for r in rows):
    sel=[r for r in rows if r['frame']==frame and r['kind']!='scene']
    assert sum(int(r['n']) for r in sel)==(4054 if frame.startswith('kelt') else 1459)
    if frame.startswith('kelt'):
        old=next(r for r in json.loads((p/'optical_ccd.json').read_text())['results'] if r['frame']==frame and r['group']=='all_hot')
        for k,t in [('full_flags','envelope'),('symmetric_flags','pair')]:
            assert sum(int(r[k]) for r in sel)==old[t]
(p/'optical_high_summary.json').write_text(json.dumps(groups,indent=2))
for k,g in groups.items(): print(k,*g.values())
