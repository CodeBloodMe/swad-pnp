"""Consistency checks for the saved camera tables, no raw data required."""
import csv,json
from pathlib import Path
p=Path('phase4_final')
meta=json.loads((p/'optical_ccd.json').read_text())
rows=list(csv.DictReader((p/'optical_ccd_sites.csv').open()))
stars=list(csv.DictReader((p/'optical_ccd_stars.csv').open()))
assert len(meta['results'])==12
for r in meta['results']:
    block=[a for a in rows if a['frame']==r['frame'] and a['group']==r['group']]
    assert len(block)==r['n']
    for k in ['envelope','lost_one','pair','narrower','narrow_floor','lp','abstain','median5']:
        if r[k] is not None:assert sum(int(a[k]) for a in block)==r[k]
    for a in block:
        assert int(a['pair'])<=int(a['envelope'])
        assert int(a['lost_one'])<=int(a['envelope'])
        assert int(a['envelope'])==(float(a['lower'])>float(a['upper']))
        if a['group']=='all_hot':assert min(float(a['dark1']),float(a['dark2']))>240
        if a['group']=='white_hot':assert int(a['raw'])==65535
        if a['group']=='star':
            assert [s['split'] for s in stars if all(s[k]==a[k] for k in ('frame','x','y'))]==['test']
assert sum(a['group']=='white_hot' for a in rows)==4
print(len(rows),'rows,',len(stars),'fits, all checks passed')
