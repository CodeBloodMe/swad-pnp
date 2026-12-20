"""Saturation morphology baseline on the same labeled top codes."""
from optical_m45 import *
from scipy.ndimage import convolve
rows=list(csv.DictReader((OUT/'optical_m45_sites.csv').open()))
out=[]
for frame in IDS[6:]:
    a=read(frame)
    for step in [1,2]:
        for kind in ['stable','star','other_hot']:
            g=[r for r in rows if int(r['frame'])==frame and white_row(r,'raw')
               and ('star' if int(r['star'])>=0 else 'stable' if white_row(r,'min_ref') else 'other_hot')==kind]
            if not g:continue
            y,x=np.array([(int(r['y']),int(r['x'])) for r in g]).T
            white=a==limit(a)
            single=sum(white[y+i*step,x+j*step] for i in [-1,0,1] for j in [-1,0,1])==1
            out.append(dict(frame=frame,step=step,group=kind,n=len(g),isolated=int(single.sum()),
                            **{k:sum(int(r[k]) for r,t in zip(g,single) if t) for k in ['envelope','pair','lacosmic']}))
for step in [1,2]:
    for kind in ['stable','star','other_hot']:
        print(step,kind,[sum(r[k] for r in out if r['step']==step and r['group']==kind) for k in ['n','isolated','envelope','pair','lacosmic']])
(OUT/'optical_m45_isolated.json').write_text(json.dumps(out,indent=2))
