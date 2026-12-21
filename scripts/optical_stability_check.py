"""Aggregate paired counts and validate saved stability outputs. Standard library only."""
from pathlib import Path
import csv,json,math
from collections import defaultdict
root=Path('phase4_final')
def read(s):
    with (root/('optical_stability_'+s+'.csv')).open() as f:return list(csv.DictReader(f))
def main():
    table=read('camera')
    keys=['camera','family','width','label','method']
    sums=['n','flags','gain','loss','skip','tight','clipped','clipped_flags']
    totals=defaultdict(lambda:dict.fromkeys(sums,0))
    match={}
    for row in table:
        group=tuple(row[k] for k in keys)
        unique=group+(row['frame'],)
        assert unique not in match
        match[unique]=row
        for k in sums:totals[group][k]+=int(row[k])
    assert len(match)==(2*2+21*3)*2*4*5
    for (*g,m,frame),r in match.items():
        base=match[(*g,'upper5',frame)]
        assert int(r['flags'])==int(base['flags'])+int(r['gain'])-int(r['loss'])
        assert int(r['flags'])+int(r['skip'])<=int(r['n'])
        if m=='fallback5':assert int(r['loss'])==0
        if m=='gram5':assert int(r['loss'])<=int(r['skip'])
    with (root/'optical_stability_totals.csv').open('w',newline='') as f:
        w=csv.writer(f)
        w.writerow(keys+sums)
        for g,counts in totals.items():
            assert counts['n']==dict(cr=2910,other=25626,sources=22914,hot=8108,star=74)[g[3]]
            w.writerow([*g,*counts.values()])
    for family in ('patch','frame'):
        for width in ('effective','aperture','floor80','floor60'):
            print(family,width,'columns: hot star cr other sources')
            for method in ('upper5','gram3','gram5','fallback5'):
                a=[totals[camera,family,width,label,method] for camera,label in [('Andor','hot'),('Andor','star'),('LCO','cr'),('LCO','other'),('LCO','sources')]]
                print(method,*[r['flags'] for r in a], 'cr skip',a[2]['skip'],'new',a[2]['gain'],'tight',a[2]['tight'])
    assert len(read('integrated'))==8 and len(read('noise'))==6
    rates=read('rates')
    assert len(rates)==11
    for key,expected in [('t3',2/3),('t5',1.)]:
        x,y=[math.log(float(r['delta'])) for r in rates[-6:]],[math.log(float(r[key])-1) for r in rates[-6:]]
        mean=lambda a:sum(a)/len(a)
        b=sum((u-mean(x))*(v-mean(y)) for u,v in zip(x,y))/sum((u-mean(x))**2 for u in x)
        saved=json.loads((root/'optical_stability_fit.json').read_text())[key]
        assert abs(b-saved)<1e-9 and abs(b-expected)<.002
    print('checks passed')
if __name__=='__main__':main()
