"""Fetch the published ACS test archive, retaining the original chunk files."""
import subprocess, json, hashlib
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
root=Path('data/acs')
root.mkdir(exist_ok=True,parents=True)
rev='264fc21341d0ea0afa7075ed4d0429459c8863c1'
repo='kmzzhang/deepCR-paper'
def fetch(entry):
    name=entry['name']
    assert name.startswith('testdata-chunk-a') and len(name)==17
    p=root/name[-2:]
    if not p.exists() or p.stat().st_size!=entry['size']:
        url=f'https://raw.githubusercontent.com/{repo}/{rev}/paper/data/{name}'
        part=p.with_suffix('.download')
        step=5*1024**2
        with part.open('wb') as target:
            for start in range(0,entry['size'],step):
                end=min(entry['size'],start+step)-1
                data=subprocess.check_output(['curl.exe','-fsSL','--max-time','90','--retry','3',
                                              '-r',f'{start}-{end}',url])
                assert len(data)==end-start+1
                target.write(data)
        part.replace(p)
    raw=p.read_bytes()
    assert len(raw)==entry['size']
    assert hashlib.sha1(f'blob {len(raw)}\0'.encode()+raw).hexdigest()==entry['sha']
    print(name,flush=True)
    return dict(chunk=p.name,bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest())
if __name__=='__main__':
    entries=json.loads(subprocess.check_output(['curl.exe','-fsSL',f'https://api.github.com/repos/{repo}/contents/paper/data?ref={rev}']))
    with ThreadPoolExecutor(4) as pool:
        rows=list(pool.map(fetch,[e for e in entries if 'chunk-' in e['name']]))
    assert len(rows)==15
    Path('phase4_final/optical_acs_manifest.json').write_text(json.dumps(rows,indent=2)+'\n')
