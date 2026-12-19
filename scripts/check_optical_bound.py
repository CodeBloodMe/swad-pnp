"""Verify the width enclosure on nested intervals around the left endpoint."""
import csv
import json
import numpy as np
from optical_camera import distance, load, OUT, ROOT


def main():
    digest=json.loads((ROOT/'ia_pnp/real_raw_summary.json').read_text())['noisy_sha256']
    raw=load('Noisy',digest)
    with (OUT/'optical_camera_decisions.csv').open() as f:
        rows=list(csv.DictReader(f))
    checks=[]
    for entry in sorted({r['entry'] for r in rows}):
        for label in ('native','injected'):
            r=next(r for r in rows if r['entry']==entry and r['label']==label)
            e,b,i,j=[int(r[k]) for k in ('entry','block','row','col')]
            y=raw[e,b,i-4:i+5:2,j-4:j+5:2].astype(float).ravel()
            y[12]=1
            for omit in (False,True):
                exact=float(r['context0.8' if omit else 'full0.8'])
                L=max(0.,np.max(np.delete(y,12) if omit else y))
                previous=0.
                for width in (1.1,.85,.801,.80001):
                    relaxed=distance(y,.8,width,omit)
                    eta=4*(.8**-2-width**-2)
                    bound=relaxed+(L-relaxed)*(-np.expm1(-eta))
                    assert previous<=relaxed+1e-7 and relaxed<=exact+1e-7 and exact<=bound+1e-7
                    previous=relaxed
                    checks.append(dict(entry=e,label=label,context=omit,right=width,
                                       relaxed=relaxed,left_optimum=exact,bound=bound))
    (OUT/'optical_bound_checks.json').write_text(json.dumps(checks,indent=2)+'\n')
    print(len(checks),'enclosures verified')


if __name__=='__main__':
    main()
