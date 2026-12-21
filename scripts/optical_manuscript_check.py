"""Recompute every table's numerical body from saved evidence, without raw images."""
from pathlib import Path
import re,json,csv
from collections import Counter
from statistics import mean
P=Path('phase4_final')
S=Path('submission/final')
def data(name):
    with (P/f'optical_{name}.csv').open(encoding='utf-8-sig') as f:return list(csv.DictReader(f))
def meta(name):return json.loads((P/f'optical_{name}.json').read_text())
def select(rows,**kw):return [r for r in rows if all(r[k]==str(v) for k,v in kw.items())]
def total(rows,k):return sum(int(r[k]) for r in rows)
def vals(rows,*keys):return [total(rows,k) for k in keys]
def expand(name):
    return re.sub(r'\\input\{([^}]+)\}',lambda m:expand(m[1]),(S/name).read_text(encoding='utf-8-sig'))
tex=expand('optical_limits.tex')
assert len(re.findall(r'\\resulttable\{',tex))==11
tables={}
def check(tag,expected):
    body=tex.split('{tab:'+tag+'}',1)[1].split(r'\bottomrule',1)[0].split(r'\midrule',1)[1]
    lines=[line for line in body.splitlines() if '&' in line]
    assert len(lines)==len(expected),(tag,lines)
    for idx,(line,wanted) in enumerate(zip(lines,expected)):
        cells=line.split('\\\\')[0].split('&')[-len(wanted):]
        for x,v in zip(cells,wanted):
            x=x.strip().replace(',','')
            digits=len(x.partition('.')[2])
            assert abs(float(x)-v)<=.500001*10**(-digits),(tag,idx,x,v)
    tables[tag]=dict(rows=len(lines),values=sum(map(len,expected)))

sidd=data('camera_decisions')
g=[select(sidd,label=k) for k in ('native','injected')]
assert [len(t) for t in g]==[247,247]
assert len({(r['entry'],r['block']) for r in sidd})==52
def fixed(w,e):
    valid=lambda r:float(r['context'+w])<=e
    return [sum(valid(r) and float(r['full'+w])>e+1e-7 for r in t) for t in g]+[sum(not valid(r) for r in t) for t in g]
def varied(e):
    return [total(t,'robust'+e) for t in g]+[len(select(t,**{'status'+e:'abstain'})) for t in g]
check('raw',[fixed('0.95',.015),varied('0.015'),varied('0.05'),fixed('0.5',.05)])
repair=[]
for m in ('retain','delete','directional_flag','retrospective','robust0.015'):
    repair.append([total(t,m) for t in g]+[mean(((float(r['median']) if int(r[m]) else 1)-float(r['reference']))**2 for r in t) for t in g])
check('repair',repair)
ccd=data('ccd_sites')
def ccdrow(k,label='all_hot'):
    return [total([r for r in ccd if f in r['frame'] and r['group']==label],k) for f in ('C084','C125')]
check('ccd',[ccdrow(k) for k in ('envelope','pair','lost_one','narrower','narrow_floor')]+[ccdrow(k,'hot') for k in ('lp','envelope')])
m45=data('m45_sites')
ref=meta('m45_comparison')['thresholds']
for a,b,c in zip(m45,data('m45_scores'),data('m45_cr'),strict=True):
    assert all(a[k]==b[k]==c[k] for k in ('frame','y','x'))
    a['psf_cr']=c['psf_cr']
    for k in ref:a['ref'+k]=int(float(b[k])>ref[k])
top=lambda r,k:int(r[k])==(65534,65528,65528,65534)[int(r['phase'])]
fixed_sites=[r for r in m45 if int(r['star'])<0]
stellar=[r for r in m45 if int(r['star'])>=0]
st=[r for r in fixed_sites if top(r,'min_ref')]
plateau=[r for r in fixed_sites if top(r,'raw')]
assert [len(t) for t in (fixed_sites,st,stellar,plateau)]==[8754,132,5894,132]
assert sum(top(r,'raw') for r in st)==131
check('stars',[[total(t,k) for t in (fixed_sites,st,stellar)] for k in ('envelope','pair','robust','narrow','direction','median','lacosmic','psf_cr','refcritical','refgaussian_ratio','reflaplace_ratio')])
high=data('high')
dark=select(high,kind='dark',stratum='high')
scene=select(high,kind='scene',stratum='high')
assert vals(dark,'n','conditional_skip','uniform_skip')==[8097,8032,8012]
assert vals(scene,'n','unsaturated','conditional_skip','uniform_skip')==[44939,44903,44623,44586]
check('high',[vals(dark,k+'_tighter',k+'_flags')+[total(scene,k+'_overwrite')] for k in ('axial','symmetric','two','full')])
frm=data('frame_metrics')
assert total(select(frm,budget='fixed',method='full'),'area')==70387712
check('budget',[[total(select(frm,reference=n,budget=h,method=k),'hits') for n in (4054,1459) for h in (1000,n)] for k in ('axial','pair','full','median','mean')])
sim=select(data('lower_sim'),label='overwrite')
check('lower',[vals([r for r in sim if r['group'].split('_')[1]==v],'base','lower','robust') for v in ('0','0.001','0.015')])
cr=select(data('lco'),scale='0.8',k=5)
check('lco',[vals(select(cr,method=m),'cr_flags','other_flags','source_flags','cr_skip') for m in ('pair','base','lower','robust','fallback','lacosmic')])
s=select(data('stability_camera'),width='floor80')
check('sensor',[[total(select(s,family=f,method=m,label=k),'flags') for k in ('hot','cr','sources')]+[total(select(s,family=f,method=m,label='cr'),'skip')] for f in ('patch','frame') for m in ('upper5','gram3','gram5','fallback5')])
s=select(s,label='cr',method='gram5',family='frame')
assert vals(s,'n','flags','gain','loss','skip','tight')==[2910,1436,0,297,298,31]
assert sum(int(r['n']) for r in select(data('stability_noise'),s='1.1'))==24576
vals_all=select(data('intervals'),split='test')
assert vals(select(vals_all,label='fault'),'interval','upper')==[173,100]
assert vals(select(vals_all,label='clip'),'interval','upper')==[0,0]
wr=meta('width_refined')
assert sum(wr['flags'])==113 and sum(wr['alternate_feasible'])==59
assert all(not(a and b) and (not (a or b) or int(r['interval'])) for a,b,r in zip(wr['flags'],wr['alternate_feasible'],vals_all,strict=True))
assert vals(select(data('lower_high'),label='high'),'base_overwritten','robust_overwritten')==[44585,44593]
new=select(data('new_camera'),scale='0.8')
assert vals(select(new,method='upper'),'peaks','cr','other','sources','saturated')==[51019,2212,7934,30149,0]
paired=data('paired_camera')
actual=[vals(select(new,method=m),'cr_flags','other_flags','repeat_flags','cr_skip') for m in ('upper','one','two','three','fallback','axial','median','lacosmic')]
actual.insert(4,[total(select(paired,label=k),'paired') for k in ('cr','other','repeat')]+[total(select(paired,label='cr'),'skips')])
check('transfer',actual)
assert [total(select(new,method=m),'hit100') for m in ('upper','one','two','three','axial','median')]==[599,664,667,655,670,669]
assert all(round(meta('redundancy_check')['slopes'][str(j)],3)==s for j,s in enumerate([1.001,1.001,.668],1))
assert round(meta('paired_check')['slope'],3)==1 and meta('paired_check')['random']==1024
grid=meta('library_summary')
assert [round(r['width'],5) for r in (grid['upper'],grid['joint'],meta('paired_library'))]==[.67130,.66828,.66688]
acs=data('acs')
assert len(acs)==288
a=select(acs,width='0.66688')
assert len(a)==96
methods=('upper','B3','B4','B5','axial','median')
assert vals(select(a,method='upper'),'stamps','cr','other')==[160,8760,62362]
check('acs',[vals(select(a,method=m),'cr_flags','other_flags','cr_skip','other_skip') for m in methods])
assert vals(select(a,method='B4',field='10190_28'),'cr_flags','cr','other')==[823,3200,53569]
assert vals(select(a,method='B4',field='10775_07'),'cr_flags','cr')==[738,914]
assert [vals(select(acs,width=s,method='B4'),'cr_flags','other_flags') for s in ('0.5','0.8')]==[[1169,0],[6118,506]]
slopes=meta('acs_check')['log_slopes']
assert round(slopes['3'],3)==1 and round(slopes['4'],3)==.670
from hashlib import sha256
proof=json.loads(Path('formal/checked.json').read_text())
for name,k in [('Optical','sha256_lf'),('OpticalReal','real_sha256_lf')]:
    source=Path(f'formal/{name}.lean').read_text(encoding='utf-8-sig')
    assert sha256(source.encode()).hexdigest()==proof[k]
for name in ('windowStability','linearAttained'):
    assert set(proof['dependencies'][name])=={'propext','Classical.choice','Quot.sound'}
bib=re.findall(r'\\bibitem\{(.*?)\}',tex)
citations=list(dict.fromkeys(item for part in re.findall(r'\\cite\{(.*?)\}',tex) for item in part.split(',')))
assert bib==citations,(bib,citations)
report=dict(tables=tables,values=sum(t['values'] for t in tables.values()),citations=len(bib),ordered=bib==citations)
print(report)
(P/'optical_manuscript_check.json').write_text(json.dumps(report,indent=2)+'\n')
