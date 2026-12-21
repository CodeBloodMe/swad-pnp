"""Public held-out LCO one-metre fields and WFC3 F606W optical calibration."""
from optical_lco_fetch import *
def new_fields():
    choose()  # get the ZIP directory, if absent
    names={}
    with ZipFile(tail) as f:
        for i in sorted(f.infolist(),key=lambda i:i.filename):
            k=Path(i.filename).name[:6]
            if '/test_set/masked_fits/' in i.filename and i.filename.endswith('_11frms_masks.fits') and k.endswith('1m0'):
                names.setdefault(k,i)
    assert len(names)==4
    return names
hst=Path('data/response/wfc3.fits')
hst_url='https://www.stsci.edu/files/live/sites/www/files/home/hst/instrumentation/wfc3/data-analysis/psf/_documents/PSFSTD_WFC3UV_F606W.fits'
def check_hst():
    hst.parent.mkdir(exist_ok=True,parents=True)
    if not hst.exists():
        subprocess.run(['curl.exe','-fsSL','--retry','2',hst_url,'-o',str(hst)],check=True)
    assert hashlib.sha256(hst.read_bytes()).hexdigest()=='9f95973f41d9dc1be1e12ac34cc0a21e210b1edd62e65f54f201b364912f8feb'
if __name__=='__main__':
    check_hst()
    from concurrent.futures import ThreadPoolExecutor
    with ThreadPoolExecutor(2) as pool:list(pool.map(download,new_fields().values()))
