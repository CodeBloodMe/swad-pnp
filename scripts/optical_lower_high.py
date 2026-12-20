"""Revisit fixed high-contrast controls with lower limits. No threshold changes."""
from optical_high import read,IDS,LEVELS,P,OUT,np,json,zlib,minimum_filter,maximum_filter,patches,save
from optical_lower import bounds
import csv

def main():
    mapped=np.minimum.reduce([read(i) for i in IDS[:6]])>=10000
    s=json.loads((OUT/'optical_m45.json').read_text())['sigma']
    rows=[]
    for h in json.loads((OUT/'optical_high_sources.json').read_text()):
        p=P/h['file']
        assert zlib.crc32(p.read_bytes())==h['crc32']
        a=np.fromfile(p,dtype='>i2',count=3072*2080,offset=2880).reshape(2080,3072).astype('i')+32768
        if h['BAYERPAT']=='RGGB':a=a[::-1,::-1]
        for k,top in enumerate(LEVELS):
            sl=np.s_[k//2::2,k%2::2]
            b=a[sl].astype('f')
            e=5*float(1.4826*np.median(abs(b-np.median(b))))
            cap=np.where(b==top,np.inf,b.astype(float)+e)
            small=minimum_filter(cap,footprint=np.arange(25).reshape(5,5)!=12)
            big=maximum_filter(cap,footprint=np.array([[0,1,0],[1,0,1],[0,1,0]]))
            valid=~maximum_filter(mapped[sl],5)
            valid[:8]=valid[-8:]=False
            valid[:,:8]=valid[:,-8:]=False
            for label,sel in [('high',np.isfinite(big)&(big>np.exp(1/(3*s*s))*small)),('missing',~np.isfinite(big))]:
                y,x=np.where(valid&sel)
                if not len(x):continue
                low=np.maximum(0,patches(b,y,x).astype(float)-e)
                res=bounds(low,patches(cap,y,x),s)
                row=dict(frame=h['file'],phase=k,label=label,total=len(x),unsaturated=int(sum(b[y,x]<top)))
                for name in ['base','lower','robust']:
                    val=res[name]
                    row[name+'_failed']=int(sum(np.isnan(val)))
                    row[name+'_native']=int(sum(b[y,x].astype(float)-e>val+1e-7))
                    row[name+'_overwritten']=int(sum((b[y,x]<top)&(top-e>val+1e-7)))
                    row[name+'_extra']=int(sum((b[y,x]<top)&(top-e>val+1e-7)&(top-e<=res['base']+1e-7)))
                rows.append(row)
    ref=json.loads((OUT/'optical_high_summary.json').read_text())
    for label in ['high','missing']:
        t={k:sum(r[k] for r in rows if r['label']==label) for k in list(rows[0])[3:]}
        print(label,t)
        assert t['base_overwritten']==ref['scene_'+label]['full_overwrite']
        assert t['total']==ref['scene_'+label]['n']
    save('optical_lower_high',rows)
if __name__=='__main__':main()
