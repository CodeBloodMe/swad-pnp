"""Audit local compatibility, scene-held-out directional scores and precision."""
import csv
import json
import numpy as np
from optical_camera import OUT, ROOT, load, distance


def main():
    with (OUT/'optical_camera.csv').open() as stream:
        rows=list(csv.DictReader(stream))
    assert len(rows)==494
    for a,b in zip(rows[::2],rows[1::2],strict=True):
        assert a['label']=='native' and b['label']=='injected'
        assert a['entry']==b['entry'] and a['block']==b['block']
        assert all((int(a[k])-int(b[k]))%2==0 for k in ('row','col'))
    info=(ROOT/'data/SIDD-CC/test_scenes_info.txt').read_text().splitlines()[1:]
    hashes=json.loads((ROOT/'ia_pnp/real_raw_summary.json').read_text())
    noisy=load('Noisy',hashes['noisy_sha256'])
    assert len(info)==len(noisy)==29
    native_max=max(float(r['directional']) for r in rows if r['label']=='native')
    for r in rows:
        e,b,i,j=[int(r[k]) for k in ('entry','block','row','col')]
        patch=noisy[e,b,i-2:i+3:2,j-2:j+3:2].ravel()
        r['median']=float(np.median(np.delete(patch,4)))
        r['retrospective']=int(float(r['directional'])>native_max)
        r['nominal']=int(float(r['context0.95'])<=.015 and float(r['full0.95'])>.0150001)
        r['retain']=0
        r['delete']=1
    summary={}
    for entry in sorted({int(r['entry']) for r in rows}):
        other=[float(r['directional']) for r in rows if int(r['entry'])!=entry and r['label']=='native']
        threshold=max(other)
        for label in ('native','injected'):
            group=[r for r in rows if int(r['entry'])==entry and r['label']==label]
            for r in group:
                r['directional_flag']=int(float(r['directional'])>threshold)
            summary[info[entry].split()[0]+'_'+label]=dict(
                count=len(group),threshold=threshold,
                directional=sum(float(r['directional'])>threshold for r in group),
                flagged=sum(float(r['context0.95'])<=.015 and float(r['full0.95'])>.0150001 for r in group))
    for label in ('native','injected'):
        group=[r for r in rows if r['label']==label]
        summary[label]=dict(directional=sum(v['directional'] for k,v in summary.items()
                                           if k.endswith('_'+label)),
                            max_slack_narrow=max(float(r['full0.5']) for r in group))
    # Audit the earlier synthetic range at the camera sites, retaining the
    # center-free context test. Compute the interval relaxation gap as well.
    for label in ('native','injected'):
        group=[r for r in rows if r['label']==label]
        for eps in (.015,.05):
            valid=excluded=compatible=undecided=0
            for r in group:
                r[f'status{eps}']='abstain'
                r[f'robust{eps}']=0
                widths=('0.8','0.95','1.1')
                if min(float(r['context'+s]) for s in widths)>eps:
                    continue
                valid+=1
                if min(float(r['full'+s]) for s in widths)<=eps:
                    compatible+=1
                    r[f'status{eps}']='compatible'
                    continue
                e,b,i,j=[int(r[k]) for k in ('entry','block','row','col')]
                y=noisy[e,b,i-4:i+5:2,j-4:j+5:2].astype(float).ravel()
                y[12]=1
                pending=[(.8,1.1,0)]
                status='excluded'
                while pending:
                    left,right,depth=pending.pop()
                    if distance(y,left,right)>eps+1e-7:
                        continue
                    mid=(left+right)/2
                    if distance(y,mid,mid)<=eps:
                        status='compatible'
                        break
                    if depth==9:
                        status='undecided'
                    else:
                        pending.extend([(left,mid,depth+1),(mid,right,depth+1)])
                excluded+=status=='excluded'
                r[f'status{eps}']=status
                r[f'robust{eps}']=int(status=='excluded')
                compatible+=status=='compatible'
                undecided+=status=='undecided'
            summary[label][str(eps)]=dict(context_witness=valid,excluded=excluded,
                                          compatible=compatible,undecided=undecided)
        for m in ['retain','delete','directional_flag','retrospective','nominal','robust0.015','robust0.05']:
            mse=[((r['median'] if r[m] else 1.)-float(r['reference']))**2 for r in group]
            summary[label][m]=dict(changed=sum(r[m] for r in group),mse=float(np.mean(mse)))
    with (OUT/'optical_camera_decisions.csv').open('w',newline='') as f:
        writer=csv.DictWriter(f,fieldnames=rows[0])
        writer.writeheader()
        writer.writerows(rows)
    (OUT/'optical_camera_audit.json').write_text(json.dumps(summary,indent=2)+'\n')
    print(summary['native'],summary['injected'])


if __name__=='__main__':
    main()
