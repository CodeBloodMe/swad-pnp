"""Retrieve header coordinates of candidate past visits for a sky-overlap audit."""
from optical_field_fetch import get, rows, write, fits, io, P, D, np, csv, subprocess, ThreadPoolExecutor
from urllib.parse import quote
from astropy.coordinates import SkyCoord
from astropy import units as u
projects={10775:[6,7,8,9],13671:[44],10190:[28],10120:[3],10342:[3],11340:[11],
          9694:[6],12058:[6],12602:[1],13804:[6],10092:[1]}
def get_frames(pid):
    path=D/f'archive{pid}.csv'
    sql=("SELECT observation_id,target_name FROM ehst.observation WHERE proposal_id='"
         +str(pid)+"' AND algorithm_name='exposure' AND instrument_name LIKE 'ACS%' ORDER BY observation_id")
    if not path.exists():
        subprocess.run(['curl.exe','-fsSL','--retry','2','--max-time','60',
           'https://hst.esac.esa.int/tap-server/tap/sync?REQUEST=doQuery&LANG=ADQL&FORMAT=csv&QUERY='+quote(sql),'-o',str(path)],check=True)
    found={}
    for r in rows(path):
        key=r['observation_id'].lower()
        if len(key)==9 and key[4:6].isdigit() and int(key[4:6]) in projects[pid]:
            found.setdefault((key[:6],r['target_name']),key)
    print(pid,found,flush=True)
    ans=[]
    for (_,field),key in found.items():
        h=fits.Header.fromfile(io.BytesIO(get(key,'hdr',0,86400)))
        ans.append(dict(program=pid,frame=key,field=field,ra=h['RA_TARG'],dec=h['DEC_TARG']))
    return ans
def main():
    with ThreadPoolExecutor(3) as pool:
        old=[t for group in pool.map(get_frames,projects) for t in group]
    write('old_pointings',old)
    def coords(table):
        return SkyCoord([float(t['ra']) for t in table]*u.deg,[float(t['dec']) for t in table]*u.deg)
    new=[t for name in ['pilot','cal','test'] for t in rows(P/f'{name}_frames.csv') if t['role']=='short']
    points=coords(old)
    matches=[]
    for pos,t in zip(coords(new),new):
        d=points.separation(pos).arcmin
        matches.append(dict(new=t['frame'],old=old[np.argmin(d)]['frame'],arcmin=min(d)))
    print('minimum separation arcmin',min(r['arcmin'] for r in matches))
    write('nearest_pointings',matches)
if __name__=='__main__':main()
