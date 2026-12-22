"""Offline numerical and cohort checks for the journal manuscript. Standard library only."""
import csv
import json
import math
from pathlib import Path
from statistics import median
from fractions import Fraction

base = Path('phase4_final')
fields = base/'fields'

def read(file):
    with file.open(encoding='utf-8-sig', newline='') as stream:
        return list(csv.DictReader(stream))

def table(key):
    return read(fields/(key+'.csv'))

def quantile(a, q=.95):
    a=sorted(a)
    x=q*(len(a)-1)
    return a[int(x)]*(1-x%1)+a[math.ceil(x)]*(x%1)

def report():
    crit=read(base/'optical_critical.csv')
    faces=json.loads((base/'optical_active_faces.json').read_text())
    assert len(faces)==16 and len(crit)==88
    certs=json.loads((base/'optical_response_rational.json').read_text())
    assert sum(len(t['filters']) for t in certs)==640
    for f in faces:
        k=f['k']
        M=Fraction(f['M'])
        assert len(f['maximizers'])==1
        w=f['maximizers'][0]
        t=sorted(map(Fraction,w['relative']))
        assert t[k]==1
        for ell in range(k,9):
            c,=[c for c in crit if c['model']==f['model'] and (int(c['k']),int(c['ell']))==(k,ell)]
            squared=max([Fraction(1)]+t[:8-ell])
            assert squared==Fraction(c['gamma2'])
            assert abs(math.sqrt(squared)-float(c['gamma']))<1e-12 and float(M)==float(c['M'])
            if k>=2:assert squared==1
    for t in certs:
        if t['k']<=2 or t['k']==4:
            print(t['model'],t['kind'],t['k'],float(max(Fraction(s['value']) for s in t['filters'])))
    assert len(table('cal_stars'))==552 and len(table('test_stars'))==575
    assert len(table('cal_frames'))==8 and len(table('test_frames'))==24
    assert not {r['field'] for r in table('cal_frames')}&{r['field'] for r in table('test_frames')}
    rad=json.loads((fields/'reference_results.json').read_text())['radius']
    cal=sorted(abs(math.log(float(r['observed'])/float(r['prediction']))) for r in table('cal_stars') if r['saturated']=='0')
    assert len(cal)==530 and abs(cal[math.ceil(.95*(len(cal)-1))]-rad)<1e-12
    sel=table('test_selection')
    print('selection',[sum(int(r[key]) for r in sel) for key in ('candidates','shape_ok','training','evaluation','saturated')])
    data=[]
    for a,b in zip(table('test_stars'),table('test_bounds'),strict=True):
        assert all(a[key]==b[key] for key in ['visit','x','y']) and a['saturated']==b['sat']
        r={**a,**b}
        u,g,gs,p=map(float,[r[i] for i in ('u','geo','gaussian','prediction')])
        assert 0<u<=g*(1+1e-6) and g<=gs*(1+1e-7) and math.isfinite(gs)
        data.append({**r,'u':u,'g':g,'gs':gs,'p':p,'lr':math.log(u/g),'valid':int(r['valid'])})
    assert len({(r['visit'],r['x'],r['y']) for r in data})==575
    ratios=[]
    for o in table('outcomes'):
        if o['sat']!='0' or o['field']=='pooled':continue
        a=[r for r in data if r['sat']=='0' and r['field']==o['field']]
        ratios.append(median(t['lr'] for t in a))
        assert len(a)==int(o['n']) and abs(ratios[-1]-float(o['ratio']))<1e-12
    assert len(ratios)==12 and abs(sum(ratios)/12+.0605264326311529)<1e-12
    for sat in ('0','1'):
        a=[r for r in data if r['sat']==sat]
        ok=[t for t in a if math.isfinite(t['p'])]
        assert (len(a),len(ok))==[(540,532),(35,33)][int(sat)]
        if sat=='0':
            assert all(t['u']>=float(t['observed']) for t in a)
            assert sum(abs(math.log(float(t['observed'])/t['p']))<=rad for t in ok)==514
        for j,key in enumerate(('u','g','gs')):
            z=[t[key]/t['p'] for t in ok]
            assert min(z)>=math.exp(-rad) and sum(v>=math.exp(rad) for v in z)==[[467,510,528],[32,33,33]][int(sat)][j]
            print('sat',sat,key,'median,95th',median(z),quantile(z))
        if sat=='1':
            for label,group in [('first',a),('unresolved',[t for t in ok if t['u']<t['p']*math.exp(rad)]),('missing',[t for t in a if not math.isfinite(t['p'])])]:
                t=group[0]
                print(label,[t[k] for k in ('field','visit','x','y','p','u','g','valid','observed')])
                print('caps',[round(z+5*math.sqrt(abs(z)+float(t['read'])**2)) if i not in (1,6) and t['dq'+str(i)]=='0' else '-' for i in range(8) for z in [float(t['v'+str(i)])]])
        for count in sorted(set(t['valid'] for t in a)):
            print('valid',count,sum(t['valid']==count for t in a))
    rr=table('restricted')
    assert len(rr)==12 and sum(int(t['valid']) for t in rr)==96
    print('restricted',median(float(t['ratio']) for t in rr))
    assert len(table('allowance_test'))==12
    for r in table('allowance_test'):
        assert abs(float(r['direct'])-float(r['reduced']))<2e-7
        assert r['point_expanded']==r['point_reduced'] or abs(float(r['point_expanded'])-float(r['point_reduced']))<1e-6
    assert len(table('boundary'))==96
    for row in table('boundary'):
        same=int(row['k'])+int(row['ell'])>=int(row['d'])-1
        assert same==(abs(float(row['known'])-float(row['unrestricted']))<1e-8)
    assert sum(int(r['count']) for r in table('injection'))==2295
    assert min(float(r['minimum']) for r in table('injection'))>1-1e-7
    assert len(table('transfer'))==4 and all(int(t['miss'])==0 for t in table('transfer'))
    assert len(table('specific'))==540
    assert sum(float(t['feasible1'])<=float(t['cap1'])+1e-8 for t in table('specific'))==193
    assert sum(float(t['feasible1'])<=1.25+1e-8 for t in table('specific'))==151
    ratios=[float(r['shared'])/float(r['sm4']) for r in table('state')]
    assert len(ratios)==22 and abs(median(ratios)-.99820565)<1e-7
    assert sum(x<.99999 for x in ratios)==14
    for r in table('replay'):
        assert float(r['max_gap'])<1.11e-10 and float(r['support'])>=1
    idx=json.loads((base/'optical_kwon_manifest.json').read_text())
    assert idx[:19]==json.loads((base/'optical_kwon_prefix.json').read_text())
    assert idx[-1]['last']+1==2174736880
    ext=base/'extension'
    classical=read(ext/'optical_kwon_classical.csv')
    covered=set()
    for split,path,expected in [
        ('prefix',base,[(37161,149),(38760,156),(41228,171),(76643,216658)]),
        ('additional',ext,[(10302,0),(10577,0),(10961,0),(13960,453)])]:
        data=read(path/'optical_kwon_science.csv')
        matched=[r for r in classical if r['split']==split]
        ids={r['frame'] for r in matched}
        assert not ids&covered and len(ids)==len(matched)
        covered.update(ids)
        for rule,want in zip(['gaussian','geometric','point','classical'],expected):
            part=matched if rule=='classical' else [r for r in data if r['rule']==rule and float(r['e'])==0]
            assert ids=={r['frame'] for r in part} and len(part)==len(ids)
            got=tuple(sum(int(t[a]) for t in part) for a in ['hit','warn'])
            assert got==want,(split,rule,got)
            counts=tuple(sum(int(t[a]) for t in part) for a in ['marked','other'])
            assert counts==((79426,400139) if split=='prefix' else (14199,2776))
    assert len(covered)==24
    print('All offline checks passed.')

if __name__=='__main__':report()
