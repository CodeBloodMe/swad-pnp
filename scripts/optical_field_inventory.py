"""Query the public ESA HST TAP catalogue and enumerate primary exposures."""
from pathlib import Path
import csv, re, subprocess, urllib.parse

P = Path("phase4_final/fields")
D = Path("data/pilot")
P.mkdir(parents=True,exist_ok=True)
D.mkdir(parents=True,exist_ok=True)
def query(pid):
    sql = ("SELECT observation_id, target_name, exposure_duration, start_time_mjd, instrument_configuration "
           "FROM ehst.observation WHERE proposal_id='"+str(pid)+"' AND algorithm_name='exposure' "
           "AND instrument_name LIKE 'ACS%' ORDER BY observation_id")
    path = D/f'wfc{pid}.csv'
    u = "https://hst.esac.esa.int/tap-server/tap/sync?REQUEST=doQuery&LANG=ADQL&FORMAT=csv&QUERY="
    if not path.exists():
        subprocess.run(['curl.exe','-fsSL','--max-time','60','--retry','2',u+urllib.parse.quote(sql),'-o',str(path)],check=True)
    data=[]
    with path.open(encoding='utf-8-sig') as f:
        for r in csv.DictReader(f):
            info=dict(t.split('=',1) for t in r['instrument_configuration'].split('|') if '=' in t)
            if 'WFC' not in info.get('DETECTOR',''): continue
            band=next((b for b in ['F606W','F814W'] if b in r['instrument_configuration']),None)
            if not band:continue
            key=r['observation_id'].lower()
            data.append(dict(program=pid,field=r['target_name'],visit=key[:6],frame=key,
                             band=band,seconds=float(r['exposure_duration']),mjd=float(r['start_time_mjd'])))
    print(pid,len(data),data[:2],flush=True)
    if data:
        with (P/f'proposal_{pid}.csv').open('w',newline='') as f:
            w=csv.DictWriter(f,fieldnames=data[0],lineterminator='\n')
            w.writeheader()
            w.writerows(data)

if __name__=='__main__':
    for pid in [10424,14074,10775]:
        query(pid)
