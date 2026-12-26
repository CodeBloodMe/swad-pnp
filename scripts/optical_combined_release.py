"""Package the measurements and analysis for the combined two-column edition."""
import ast
from hashlib import sha256
from pathlib import Path
import zipfile

from optical_release import dependencies

def package():
    root=Path('submission')
    output=root/'final'/'optical_evidence.zip'
    data=Path('phase4_final')
    files=dependencies()
    todo=['optical_'+stem for stem in (
        'publication','completion','grid_audit','pixel','paper_check','matched_geometry',
        'combined_check','guard_cost','guard_replay','guard_subset','journal_check','site','site_fetch','site_extract','site_lco',
        'ccd','ccd_check','m45','m45_check','m45_fetch','m45_cr','m45_compare',
        'm45_orientation','m45_radius','m45_isolated','m45_crossfield',
        'high','high_fetch','high_check','lco','lco_fetch','lco_check','lco_audit',
        'stability','stability_check','stability_sim','lower','gap_check','pairs_check',
        'conditional','envelope','paired','redundancy','sharp_four','release',
        'combine','twocolumn','combined_release')]
    while todo:
        path=Path('scripts')/(todo.pop()+'.py')
        if path in files:continue
        files.add(path)
        for node in ast.walk(ast.parse(path.read_text(encoding='utf-8-sig'))):
            names=[]
            if isinstance(node,ast.Import):names=[v.name for v in node.names]
            if isinstance(node,ast.ImportFrom):names=[node.module]
            for name in names:
                if name and (Path('scripts')/(name+'.py')).is_file():todo.append(name)
    for d in ('fields','extension'):
        files.update(p for p in (data/d).iterdir() if p.suffix in ('.csv','.json','.md','.gz')
                     and not p.name.startswith(('grid_summary_','grid_failures_')))
    for stem in ['kwon_*','response_rational.json','response_exact.csv','active_faces.json',
                 'critical.csv','lp_equal.csv','lp_profiles_wide.csv','signed_filter.csv',
                 'signed_mixture.csv','universal_bank.csv','universal_dual.csv','ccd*','m45*',
                 'site*','lco*','high*','stability*','gap*','pairs*','redundancy*','paired*']:
        files.update(p for p in data.glob('optical_'+stem) if p.suffix in ('.csv','.json'))
    files.update(data.glob('*PROTOCOL.md'))
    files.add(data/'combined_check.json')
    files.update([Path('pyproject.toml'),Path('uv.lock'),Path('.python-version')])
    files.update(p for p in Path('formal').iterdir() if p.is_file() and p.name!='.gitignore')
    files.update(p for p in (root/'combined').glob('*.tex') if p.name!='abstract.tex')
    files.update(root/'journal'/p for p in ['article.tex','camera.tex','discussion.tex','noise.tex',
                     'references.tex','theory.tex','transfer.tex','REPRODUCTION.md','supplement.tex'])
    files.update(root/'final'/'archive'/('optical_'+k+'.tex') for k in
                 ['limits','sharp','pairs','adaptive','lower','stability','site','redundancy',
                  'andor','m45','high','lco','site_results'])
    files.add(root/'final'/'optical_limits.tex')
    files.add(root/'final'/'optical_supplement.tex')
    files.add(root/'final'/'optical_supplement.pdf')
    files.add(data/'paper_check.json')
    sources={p.as_posix():p.read_bytes() for p in files}
    sources['README.md']=(root/'combined'/'README.md').read_bytes()
    sources['submission/combined/README.md']=sources['README.md']
    sources['MANIFEST.sha256']=''.join(sha256(v).hexdigest()+'  '+k+'\n'
                                      for k,v in sorted(sources.items())).encode()
    with zipfile.ZipFile(output,'w') as z:
        for name,value in sorted(sources.items()):
            z.writestr(zipfile.ZipInfo(name,date_time=(2026,1,1,0,0,0)),value,compress_type=zipfile.ZIP_DEFLATED)
    with zipfile.ZipFile(output) as z:
        assert z.testzip() is None
        assert all(z.read(k)==v for k,v in sources.items())
        print('verified',len(z.namelist()),'files, bytes',output.stat().st_size)

if __name__=='__main__':package()
