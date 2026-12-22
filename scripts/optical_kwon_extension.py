"""Verify the complete archive, isolate new frames, retain untouched prefix scores."""
from pathlib import Path
import os, json, csv, hashlib
os.environ['OMP_NUM_THREADS']='1'
import optical_kwon_extract as ex
import optical_kwon_score as sc
import optical_kwon_check as ck
import numpy as np
import astroscrappy

out=Path('phase4_final')
target=out/'extension'
target.mkdir(exist_ok=True)
def records(p):
    with p.open() as f:return list(csv.DictReader(f))
def save(name,rows):
    with (target/f'optical_{name}.csv').open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=rows[0],lineterminator='\n')
        w.writeheader()
        w.writerows(rows)

def run():
    manifest=json.loads((out/'optical_kwon_manifest.json').read_text())
    assert manifest[:19]==json.loads((out/'optical_kwon_prefix.json').read_text())
    previous={r['frame']:r for r in records(out/'optical_kwon_samples.csv')}
    oldpeaks=ex.dest
    sc.out=ck.out=target
    ex.save=sc.save=save
    ex.dest=sc.dest=ex.folder/'complete'
    original=ex.peaks
    def with_lacosmic(buf,tile):
        p=original(buf,tile)
        if not len(p):return np.empty((0,30))
        a=np.load(ex.io.BytesIO(buf),allow_pickle=False)
        flag,_=astroscrappy.detect_cosmics(np.ascontiguousarray(a[0],dtype='f4'),
             inmask=np.ascontiguousarray(a[2]>0),gain=1.,readnoise=5.,satlevel=70000.,niter=4)
        return np.column_stack([p,flag[p[:,1].astype(int),p[:,2].astype(int)]])
    # Preserve a matched native-tile control, without changing archived optical inputs.
    ex.peaks=with_lacosmic
    ex.run()
    samples=records(target/'optical_kwon_samples.csv')
    assert set(previous)<={r['frame'] for r in samples}
    lac=[]
    for t in samples:
        k=t['frame']
        f=ex.dest/(k+'.npy')
        a=np.load(f,allow_pickle=False)
        y=a[:,3]>0
        z=a[:,-1]>0
        if k in previous:
            assert previous[k]==t
            assert np.array_equal(a[:,:29],np.load(oldpeaks/f.name,allow_pickle=False))
        lac.append(dict(frame=k,split='prefix' if k in previous else 'additional',marked=y.sum(),
                        other=(~y).sum(),hit=(z&y).sum(),warn=(z&~y).sum()))
        np.save(f,a[:,:29])
    save('kwon_classical',lac)
    save('kwon_inventory',samples)
    new=[r for r in samples if r['frame'] not in previous]
    save('kwon_samples',new)
    bands=sorted(set(r['frame'].split('_')[0] for r in new))
    save('kwon_science',[r for band in bands for r in sc.score(band)])
    save('kwon_replay',[t for band in bands for t in ck.replay(band)])
    print('Verified prefix, additional frames', len(new),flush=True)
if __name__=='__main__':run()
