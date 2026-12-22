"""Verify fixed coordinates against a different target observed by the same device."""
from pathlib import Path
import io,zipfile,zlib,struct,json
from optical_m45_fetch import P,fetch
import optical_m45_fetch as source
from optical_m45 import read,IDS,OUT,np,TOP,limit
ref=np.minimum.reduce([read(i) for i in IDS[:6]])
keep=ref>=10000
keep[:16]=keep[-16:]=False
keep[:,:16]=keep[:,-16:]=False
results=[]
for filename,size in [('NGC1342-20221125.zip',1932419204),('M77-20221101.zip',1423424794)]:
    source.URL='https://zenodo.org/records/7399412/files/'+filename
    entries=zipfile.ZipFile(io.BytesIO(fetch(size-65536,size-1))).infolist()
    fits=[e for e in entries if e.filename.endswith('.fits')]
    for e in [fits[0],fits[len(fits)//2]]:
        start=e.header_offset+size-65536
        buf=fetch(start,start+e.compress_size+255)
        raw=zlib.decompress(buf[30+sum(struct.unpack_from('<HH',buf,26)):],-15)
        assert zlib.crc32(raw)==e.CRC
        h=raw[:2880].decode('ascii')
        meta={h[i:i+8].strip():h[i+10:i+32].split('/')[0].strip().strip("'") for i in range(0,2880,80)}
        info={k:meta[k] for k in ['INSTRUME','EXPOSURE','DATE-OBS','GAIN','TEMP','NAXIS1','NAXIS2','BAYERPAT']}
        print(e.filename,info,flush=True)
        if 'stellina-7ba7ce' not in h:break
        assert '3072' in h and '2080' in h and '32768' in h
        a=np.frombuffer(raw,dtype='>i2',offset=2880,count=3072*2080).reshape(2080,3072).astype('i')+32768
        info['unrotated_above5000']=int((a[keep]>5000).sum())
        if info['BAYERPAT'].strip()=='RGGB':a=a[::-1,::-1]
        assert info['BAYERPAT'].strip() in ('RGGB','BGGR')
        np.save(P/(filename[:-4]+'_'+Path(e.filename).stem+'.npy'),a)
        info.update(name=e.filename,above5000=int((a[keep]>5000).sum()),above10000=int((a[keep]>=10000).sum()),
                    stable_top=int(((a==limit(a))[keep&(ref==limit(ref))]).sum()),top_sensor=int((a==limit(a)).sum()),
                    control_above5000=int((a[np.roll(keep,71,axis=1)]>5000).sum()))
        results.append(info)
        (OUT/'optical_m45_orientation.json').write_text(json.dumps(results,indent=2))

