"""Separate LCO acquisition for the individual-site rule."""
from optical_lco_fetch import choose,tail,ZipFile,Path,download
from concurrent.futures import ThreadPoolExecutor

def last():
    choose()
    groups={}
    with ZipFile(tail) as f:
        for i in sorted(f.infolist(),key=lambda i:i.filename):
            if '/test_set/masked_fits/' in i.filename and i.filename.endswith('_11frms_masks.fits'):
                groups.setdefault(Path(i.filename).name[:6],[]).append(i)
    assert len(groups)==11 and min(map(len,groups.values()))>1
    return {k:v[-1] for k,v in groups.items()}

if __name__=='__main__':
    with ThreadPoolExecutor(2) as pool:
        tasks={k:pool.submit(download,i) for k,i in last().items()}
        failures={k:str(p.exception()) for k,p in tasks.items() if p.exception()}
    if failures:raise RuntimeError(failures)
