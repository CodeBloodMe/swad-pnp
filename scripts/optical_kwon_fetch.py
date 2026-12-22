"""Fetch only the public ACS test archive, with bounded resumable ranges."""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import hashlib,subprocess,json,time,sys

folder=Path('data/kwon')
url='https://zenodo.org/records/4295902/files/deepCR.ACS-WFC.test.tar'
N=2174736880
STEP=64*1024*1024
def fetch(i):
    path=folder/f'test_{i:02d}.bin'
    a,b=i*STEP,min((i+1)*STEP,N)-1
    if not path.exists() or path.stat().st_size!=b-a+1:
        temp=path.with_suffix('.partial')
        failures=0
        while not temp.exists() or temp.stat().st_size<b-a+1:
            offset=temp.stat().st_size if temp.exists() else 0
            piece=temp.with_suffix('.range')
            result=subprocess.run(['curl.exe','-fsSL','--max-time','230','--speed-limit','16384',
                       '--speed-time','45','--connect-timeout','25','--max-filesize',str(b-a+1-offset),
                       '-r',f'{a+offset}-{b}',url,'-o',str(piece),'-w','%{http_code}'],
                       capture_output=True,text=True)
            if result.stdout=='206' and piece.exists() and 0<piece.stat().st_size<=b-a+1-offset:
                with temp.open('ab') as target:
                    target.write(piece.read_bytes())
                piece.unlink()
            else:
                failures+=1
                if failures>=5:
                    raise IOError((i,result.stdout,result.stderr))
                time.sleep(failures*5)
        assert temp.stat().st_size==b-a+1
        temp.replace(path)
    digest=hashlib.sha256(path.read_bytes()).hexdigest()
    print('verified size',i,b-a+1,flush=True)
    return dict(file=path.name,first=a,last=b,sha256=digest)

if __name__=='__main__':
    folder.mkdir(exist_ok=True,parents=True)
    if '--prefix' in sys.argv:
        manifest=Path('phase4_final/optical_kwon_prefix.json')
        rows=[fetch(i) for i in range(19)]
        if manifest.exists():
            assert json.loads(manifest.read_text())==rows
        else:
            manifest.write_text(json.dumps(rows,indent=2)+'\n')
        sys.exit(0)
    with ThreadPoolExecutor(3) as pool:rows=list(pool.map(fetch,range((N+STEP-1)//STEP)))
    # Zenodo's published checksum is for the entire archive.
    checksum=hashlib.md5(usedforsecurity=False)
    for row in rows:
        checksum.update((folder/row['file']).read_bytes())
    assert checksum.hexdigest()=='f26f2c196d4fa5af87fafcfc317fcef9'
    print('full archive checksum verified',flush=True)
    manifest=Path('phase4_final/optical_kwon_manifest.json')
    if manifest.exists():
        assert json.loads(manifest.read_text())==rows
    else:
        manifest.write_text(json.dumps(rows,indent=2)+'\n')
