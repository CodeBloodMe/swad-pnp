from optical_m45 import *
rows=list(csv.DictReader((OUT/'optical_m45_sites.csv').open()))
m=json.loads((OUT/'optical_m45.json').read_text())
ref=blobs(read(1))
ref=ref[sum(cdist(ref+shift,blobs(read(i))).min(1)<5 for shift,i in zip(m['training_shifts'],IDS))>=5]
audit=[]
for r in rows:
    if int(r['star'])<0:continue
    shift=next(f['shift'] for f in m['frames'] if f['frame']==int(r['frame']))
    r['distance']=float(np.linalg.norm(ref[int(r['star'])]+shift-[int(r['y']),int(r['x'])]))
    assert r['distance']<=16
for radius in [4,8,12,16]:
    sel=[r for r in rows if r.get('distance',99)<=radius]
    audit.append(dict(radius=radius,n=len(sel),tracks=len(set(r['star'] for r in sel)),
                  **{k:sum(int(r[k]) for r in sel) for k in ['envelope','pair','direction','median','lacosmic']}))
print(audit)
(OUT/'optical_m45_radius.json').write_text(json.dumps(audit,indent=2))
