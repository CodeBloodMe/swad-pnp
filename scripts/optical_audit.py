"""Paired resampling, retrospective score envelopes and a mismatch counterexample."""
import csv
import json
import numpy as np
from optical_intervals import OUT, LIMIT, EPS, STEP, design, interval_test

with (OUT/'optical_intervals.csv').open() as stream:
    rows = [r for r in csv.DictReader(stream) if r['split']=='test']
assert len(rows)==544
photos = sorted({r['photo'] for r in rows})
assert len(photos)==68
groups = [[r for r in rows if r['photo']==p] for p in photos]
assert all(len(g)==8 for g in groups)
rng=np.random.default_rng(1203)
draws=rng.integers(0,68,(20000,68))


def errors(method):
    return np.array([sum(float(r['delete' if int(r[method]) else 'keep']) for r in g)
                     /sum(int(r['ring']) for r in g) for g in groups])


audit={'relative_reduction_percent':{},'test_tuned_zero_fp_counts':{}}
for method in ('directional_flag','upper','all_keep','oracle','lap_flag'):
    base=errors(method)
    chosen=errors('interval')
    gain=100*(1-chosen[draws].mean(1)/base[draws].mean(1))
    audit['relative_reduction_percent'][method]=dict(
        mean=100*(1-chosen.mean()/base.mean()),ci=np.quantile(gain,[.025,.975]).tolist(),
        wins=int(sum(chosen<base)))
for m in ('directional','psf','lap'):
    threshold=max(float(r[m]) for r in rows if r['label']=='clip')
    audit['test_tuned_zero_fp_counts'][m]=sum(float(r[m])>threshold for r in rows)
for j in range(4):
    group=[r for r in rows if int(r['feature'])==j and r['label']=='fault']
    audit[str(j)]={m:sum(int(r[m]) for r in group) for m in ('interval','upper','directional_flag')}

# A single nonnegative point with a just-saturated center. Check upper-only
# contradiction from the symmetric pair where possible, even if other
# constraints would themselves flag PSF mismatch.
real,_=design(.80)
assumed,_=design(.95)
obs=np.rint(np.minimum(1,real[:,40]/real[12,40]*1.001)/STEP)*STEP
pair=(assumed[11]+assumed[13])/(2*np.exp(-.5/.95**2))
assert np.all(pair>=assumed[12]-1e-12)
cap=(obs[11]+EPS+STEP/2)/np.exp(-.5/.95**2)
assert cap<LIMIT
audit['false_rejection_example']=dict(true_width=.8,assumed_width=.95,
                                      actual_center=1.001,upper=float(cap),limit=LIMIT)
out=json.dumps(audit,indent=2)
(OUT/'optical_audit.json').write_text(out+'\n')
print(out)
