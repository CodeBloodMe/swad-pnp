"""Public ACS native detector slices with header and HTTP range verification."""
from optical_field_inventory import P, D, csv, subprocess, re
from concurrent.futures import ThreadPoolExecutor
from astropy.io import fits
import hashlib, io, sys, json, time
import numpy as np
from pathlib import Path

WIDTH, HEIGHT = 4096, 2048
H = 320
root = D/'parts'
root.mkdir(exist_ok=True)
def rows(path):
    with path.open() as f:
        return list(csv.DictReader(f))
def write(name,r):
    with (P/(name+'.csv')).open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=r[0],lineterminator='\n')
        w.writeheader()
        w.writerows(r)

def choose():
    pilot=rows(P/'proposal_10424.csv')
    sel=[r for r in pilot if r['frame'] in ['j97101baq','j97101bbq']]
    for i,r in enumerate(sel):
        r.update(split='pilot',role=['short','long'][i])
    a=rows(P/'proposal_14074.csv')
    for key in sorted({r['visit'] for r in a}):
        bucket=sorted([r for r in a if r['visit']==key],key=lambda x:float(x['mjd']))
        assert len(bucket)==5 and float(bucket[0]['seconds'])<=60<float(bucket[1]['seconds'])
        for i,r in enumerate(bucket[:2]):
            r.update(split='cal' if key[-2:] in ['01','09','24','27'] else 'test',role=['short','long'][i])
            sel.append(r)
    return sel
def get(key,label,lo,size):
    path=root/(key+'_'+label+'.bin')
    if path.exists():
        data=path.read_bytes()
        assert len(data)==size
        return data
    url=f'https://stpubdata.s3.amazonaws.com/hst/public/{key[:4]}/{key}/{key}_flt.fits'
    tmp=path.with_suffix('.part')
    for i in range(4):
        ans=subprocess.run(['curl.exe','-fsSL','--connect-timeout','20','--max-time','200',
            '-r',f'{lo}-{lo+size-1}','-D','-','--max-filesize',str(size),'-o',str(tmp),url],capture_output=True)
        tag=f'content-range: bytes {lo}-{lo+size-1}/'
        if not ans.returncode and tag in ans.stdout.decode('latin1').lower() and tmp.stat().st_size==size:
            tmp.replace(path)
            return path.read_bytes()
        print(key,label,ans.returncode,ans.stderr[:140],flush=True)
        time.sleep(2+i*3)
    raise OSError(key+' '+label)

def grab(r):
    key=r['frame']
    log=[]
    def part(label,pos,n):
        buf=get(key,label,pos,n)
        log.append(dict(frame=key,part=label,offset=pos,bytes=n,sha256=hashlib.sha256(buf).hexdigest()))
        return buf
    stream=io.BytesIO(part('hdr',0,86400))
    h=fits.Header.fromfile(stream)
    s=fits.Header.fromfile(stream)
    assert h['ROOTNAME'].lower()==key and int(h['PROPOSID'])==int(r['program'])
    assert abs(h['EXPTIME']-float(r['seconds']))<.01 and h['FILTER1']==r['band'] or (abs(h['EXPTIME']-float(r['seconds']))<.01 and h['FILTER2']==r['band'])
    assert (s['EXTNAME'],s['BITPIX'],s['CCDCHIP'],s['NAXIS1'],s['NAXIS2'])==('SCI',-32,2,WIDTH,HEIGHT)
    assert s['BUNIT'].strip().upper()=='ELECTRONS'
    sci=stream.tell()
    sy=round(1024-H/2-h['POSTARG2']/.05)
    assert 0<=sy<=HEIGHT-H
    length=((WIDTH*HEIGHT*4+2879)//2880)*2880
    err=sci+length
    a=io.BytesIO(part('errhdr',err,14400))
    he=fits.Header.fromfile(a)
    assert he['EXTNAME']=='ERR' and he['NAXIS1']==WIDTH and he['BITPIX']==-32
    dq=err+a.tell()+length
    b=io.BytesIO(part('dqhdr',dq,14400))
    hd=fits.Header.fromfile(b)
    assert hd['EXTNAME']=='DQ' and hd['NAXIS1']==WIDTH and hd['BITPIX']==16
    dq+=b.tell()
    print(key,r['field'],sy,h['POSTARG1'],h['POSTARG2'],s['CRVAL1'],s['CRVAL2'],flush=True)
    part('sci',sci+4*WIDTH*sy,H*WIDTH*4)
    part('dq',dq+2*WIDTH*sy,H*WIDTH*2)
    info=dict(**r,start=sy,rows=H,ra=h['RA_TARG'],dec=h['DEC_TARG'],dx=h['POSTARG1'],dy=h['POSTARG2'],
        gain=h['CCDGAIN'],readnoise=max(h['READNSE'+k] for k in 'ABCD'),date=h['DATE-OBS'])
    return info,log

def image(r):
    fn=r['frame']
    return tuple(np.fromfile(root/(fn+'_'+kind+'.bin'),dtype=d).reshape(H,WIDTH).astype(t)
                 for kind,d,t in [('sci','>f4',float),('dq','>i2',np.uint16)])
if __name__=='__main__':
    selected=choose()
    write('design',selected)
    with ThreadPoolExecutor(4) as pool:
        for name in ('pilot','cal','test'):
            jobs=[r for r in selected if r['split']==name]
            res=list(pool.map(grab,jobs))
            write(name+'_frames',[a for a,b in res])
            write(name+'_hashes',[t for a,b in res for t in b])
