"""Additional paired GO-10775 images, screened without using target photometry."""
from optical_field_fetch import P,rows,write,get,grab,io,fits,ThreadPoolExecutor
def main():
    cat=rows(P/'proposal_10775.csv')
    def meta(r):
        try:
            buf=get(r['frame'],'hdr',0,86400)
            h=fits.Header.fromfile(io.BytesIO(buf))
            assert h['ROOTNAME'].lower()==r['frame']
            return (h['POSTARG1'],h['POSTARG2'])
        except Exception as e:
            print(r['frame'],str(e)[:80])
            return None
    plan=[]
    for v in sorted(set(t['visit'] for t in cat))[:16]:
        if v in ['j9l906','j9l907','j9l908','j9l909']:continue
        a=sorted([r for r in cat if r['visit']==v and r['band']=='F606W'],key=lambda r:float(r['mjd']))
        if len(a)>1 and float(a[0]['seconds'])<=60<float(a[1]['seconds']):plan.append(a[:2])
    print('pairs',len(plan),flush=True)
    with ThreadPoolExecutor(4) as pool:
        pos=list(pool.map(meta,[t for pair in plan for t in pair]))
        ok=[]
        report=[]
        for (a,b),x,y in zip(plan,pos[::2],pos[1::2]):
            report.append(dict(visit=a['visit'],field=a['field'],short=a['frame'],long=b['frame'],pos1=x,pos2=y,keep=int(x is not None and x==y)))
            print(report[-1],flush=True)
            if x is not None and x==y:
                ok.extend([dict(a,role='short',split='extra'),dict(b,role='long',split='extra')])
        write('extra_screen',report)
        if not ok:return
        res=list(pool.map(grab,ok))
        write('extra_frames',[v for v,h in res])
        write('extra_hashes',[t for v,h in res for t in h])
if __name__=='__main__':main()
