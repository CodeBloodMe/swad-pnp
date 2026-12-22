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
assert len(re.findall(r'\\resulttable\{',tex))==18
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
ad,pool,oracle = map(data,('adaptive','adaptive_pool','adaptive_oracle'))
def row_counts(group):
    assert [total(group,key) for key in ('cr','unmarked')]==[12850,92247]
    def breach(g):
        return 100*total(g,'warn')>total(g,'unmarked')
    fields = {r['field'] for r in group}
    assert len(fields)==4
    return [total(group,'hit'),total(group,'warn'),sum(breach(select(group,field=f)) for f in fields)]
byfield = [r for r in pool if r['group']!='all']
check('adaptive',[row_counts(select(ad,method=m)) for m in ('fixed','wide','adaptive','paired')]
      + [row_counts(select(pool,group='all',method='upper'))]
      + [row_counts(select(byfield,method=m)) for m in ('upper','axial','median')]
      + [row_counts(select(oracle,method='upper',rule=k)) for k in ('common','field')])
assert total(select(ad,method='fixed'),'N')==210504
assert len(select(ad,method='adaptive',rank=0))==6
assert [total(select(ad,method=m),'hit') for m in ('previous','prev_fixed','prev_same')]==[4627,4693,4665]
lib = data('adaptive_library')
assert [[total(select(lib,log_drop=e),k) for e in (0,.005,.01,.025,.05)]
        for k in ('hull','violations')]==[[94,130,163,272,384],[5,3,2,0,0]]
stats = data('adaptive_oracle_splits')
gains = []
for seed in range(100):
    subset=select(stats,seed=seed)
    assert len(subset)==4
    if all(100*int(r['adaptive_warn'])<=int(r['unmarked']) for r in subset):
        gains.append(total(subset,'adaptive_hit')-total(subset,'hit'))
assert [len(gains),min(gains),sorted(gains)[49],max(gains)]==[99,1315,1494,1651]
from hashlib import sha256
proof=json.loads(Path('formal/checked.json').read_text())
for name,k in [('Optical','sha256_lf'),('OpticalReal','real_sha256_lf')]:
    source=Path(f'formal/{name}.lean').read_text(encoding='utf-8-sig')
    assert sha256(source.encode()).hexdigest()==proof[k]
for name in ('survivePair','surviveSide'):
    assert set(proof['dependencies'][name]) <= {'propext','Classical.choice','Quot.sound'}
from statistics import median
direction = data('direction')
assert len(direction)==64
for r in direction:
    t,k,cost = float(r['t']),int(r['k']),int(r['min_suppressions'])
    if t==0:
        assert cost==14-2*k and float(r['excess'])==1/64
    elif t<=1/32 and k>=4:
        assert cost==7-k and float(r['excess'])==t*t/8
    elif t==1/8:
        assert cost==0
loose = data('loose_caps')
assert len(loose)==9 and float(loose[0]['excess'])==1/64
assert all(int(r['failed_groups'])==2 for r in loose)
exposure = data('acs_sensitivity')
assert len(exposure)==16 and sorted(int(r['net_rule']) for r in exposure)==[-1]+[0]*15
changes = [100*(int(r['broad'])-int(r['narrow']))/int(r['n']) for r in exposure]
assert [round(f(changes),2) for f in (min,median,max)]==[37.05,63.70,68.02]
for phrase in ['63.70','37.05','68.02','32 endpoint configurations','2k+s\\le13']:
    assert phrase in tex,phrase
for name in ('windowStability','linearAttained'):
    assert set(proof['dependencies'][name])=={'propext','Classical.choice','Quot.sound'}
budgets=data('mass_budgets')
mass=[]
for name,width in [('point',.66688),('point',.64),('integrated',.66688),('measured',.66688),('WFC3',.66688)]:
    g=select(budgets,kind=name,width=width)
    assert len(g)==4 and total(g,'skip')==total(g,'below')==0
    b,=select(g,k=0)
    v,=select(g,k=3)
    mass.append([int(v['n']),float(v['baseline']),float(b['excess']),float(v['excess']),int(v['tighter'])])
check('mass',mass)
smart=select(data('mass_camera'),camera='SIDD',width=.8,err=.015)
assert len(data('mass_sites'))==814
assert [total(select(smart,method=m),'below') for m in ('upper','paired','median','axial')]==[2,2,577,813]
assert total(select(smart,method='paired'),'gain1')==2
assert max(float(r['exact']) for r in data('mass_numerics'))<7e-13
assert [int(r['many']) for r in data('mass_bridge_summary')]==[12,0,0,0]
# New main-paper comparisons. Reconstruct all cells from the stored decisions.
univ=data('universal_verification')
assert len(univ)==510 and max(float(r['gap']) for r in univ)<1.1e-10
exact=data('response_exact')
assert len(exact)==20 and total(exact,'programs')==640
from fractions import Fraction
rational=meta('response_rational')
assert len(rational)==20
for t,cert in zip(exact,rational,strict=True):
    assert (t['model'],t['kind'],int(t['k']))==(cert['model'],cert['kind'],cert['k'])
    assert len(cert['filters'])==int(t['programs'])
    ratio=Fraction(cert['lower'])
    assert ratio==Fraction(cert['upper'])==max(Fraction(f['value']) for f in cert['filters'])
    assert float(t['lower'])==float(ratio)
    if int(t['k'])>=2:
        assert len(cert['witness']['loose_bright'])<=int(t['k']) and int(t['same'])
check('cost',[[float(select(exact,model=m,kind=('signed' if known and k<2 else 'universal'),k=k)[0]['lower'])
      for k in (0,1,2,4)] for m in ('core','wide') for known in (False,True)])
lco_site=data('site_lco')
assert len(lco_site)==231
assert len({r['exposure'] for r in lco_site})==33
assert vals(select(lco_site,method='U'),'n','cr','other','repeat')==[137612,5399,36100,71812]
check('site',[vals(select(lco_site,method=m),'cr_flags','cr_skip','repeat_flags','repeat_skip')
              for m in ('U','T4','B4','C4')])
peaks=data('site_peaks')
assert len(peaks)==1562
assert [sum(float(r[m])<float(r['U'])-1e-5*float(r['center']) for r in peaks)
        for m in ('C4','T4','B4')]==[57,56,11]
control=data('full_controls')
full=data('full_science')
cells=[]
for rule in ('axial','mean','gaussian','geometric','point'):
    cell=[]
    for m in ('core','wide'):
        part=select(full,model=m,e=0) if rule=='point' else select(control,model=m,rule=rule)
        assert len(part)==16
        cell+=vals(part,'hit','warn')
    cells.append(cell)
check('full',cells)
assert vals(select(full,model='wide',e=0),'cr','other')==[26038,184122]
assert total(select(full,model='wide',e=.025),'hit')==12005
assert min(int(r['extra']) for r in select(control,rule='geometric',model='wide'))==16
assert total(data('full_replay'),'unresolved')==0
assert len(data('full_replay'))==4
assert [int(r['test_fail']) for r in data('lp_equal')]==[2597,0,86,13,2736,0,200,50]
single,=select(data('response_single'),model='core',split='cal',k=4)
for label in ('d','b'):
    for i in range(8):
        x=f"{float(single[label+str(i)]):.3f}".lstrip('0')
        assert '{'+x+'}' in tex, x
for key,digest in json.loads(Path('formal/site_checked.json').read_text())['hashes'].items():
    assert sha256(Path(f'formal/{key}.lean').read_text(encoding='utf-8-sig').encode()).hexdigest()==digest
samples=data('kwon_samples')
extra=data('kwon_science')
replay=data('kwon_replay')
assert len(samples)==20 and len({t['frame'].rsplit('_',1)[0] for t in samples})==7
assert all(vals([t],'first','last','available','used')==[1,210,210,30] and not t['missing'] for t in samples)
assert len(meta('kwon_prefix'))==19 and len(replay)==4 and total(replay,'unresolved')==0
cells=[]
for method,e in [('gaussian',0),('geometric',0),('point',0),('point',.025),('transfer',0),('retrospective',0)]:
    line=[]
    for band,m,p,n,h,a,b in [('f435w',9,273780,106624,25698,100,313),('f814w',11,486720,372941,53728,17,1056)]:
        rows=select(extra,rule=method,band=band,e=e)
        assert len(rows)==m and vals(rows,'marked','other')==[h,n-h]
        assert {t['frame'] for t in rows}=={t['frame'] for t in samples if t['frame'].startswith(band)}
        assert {int(t['profiles']) for t in rows}=={p}
        assert {int(t['excluded']) for t in rows}=={dict(transfer=a,retrospective=b).get(method,0)}
        if method=='point':
            one,=select(replay,band=band,e=e)
            assert vals([one],'cases','hit','warn')==[n]+vals(rows,'hit','warn')
        line+=vals(rows,'hit','warn')
    cells.append(line)
check('kwon',cells)
gain=select(extra,rule='geometric',e=0)
assert min(int(t['gain']) for t in gain)==5 and max(int(t['gain']) for t in gain)==203
assert vals(gain,'gain','loss','new_warn','lost_warn')==[2468,0,15,0]
assert total([r for r in gain if '10342_3_' in r['frame']],'new_warn')==11
visits=[]
for group in sorted({r['frame'].rsplit('_',1)[0] for r in gain}):
    z=[r for r in gain if r['frame'].rsplit('_',1)[0]==group]
    n,h,a,b=vals(z,'marked','gain','other','new_warn')
    visits.append([n,h,100*h/n,a,b])
    assert '/'.join(group.split('_')[1:])+' &' in tex
    assert (r'\rule{%.2fpt}'%(650*h/n)) in tex
check('visits',visits)
bib=re.findall(r'\\bibitem\{(.*?)\}',tex)
citations=list(dict.fromkeys(item for part in re.findall(r'\\cite\{(.*?)\}',tex) for item in part.split(',')))
assert bib==citations,(bib,citations)
report=dict(tables=tables,values=sum(t['values'] for t in tables.values()),citations=len(bib),ordered=bib==citations)
print(report)
(P/'optical_manuscript_check.json').write_text(json.dumps(report,indent=2)+'\n')
