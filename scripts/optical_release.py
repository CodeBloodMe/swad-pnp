"""Build a small deterministic archive. No raw telescope data or TeX class is included."""
import ast
from pathlib import Path
from hashlib import sha256
import zipfile

def dependencies():
    todo=['optical_'+name for name in (
        'extra','spatial','bank_study','robust','noise','photon_rate','focus_guard','extension_check',
        'universal','response_signed','response_exact','allowance','field_inventory','field_fetch',
        'reference','caps','field_results','budget_tests','journal_sensitivity','journal_check','journal_replay',
        'restricted','state','local_test','kwon_fetch','kwon_extract','kwon_score','kwon_check','kwon_extension')]
    included=set()
    while todo:
        module=todo.pop()
        path=Path('scripts')/(module+'.py')
        if path in included:continue
        included.add(path)
        for node in ast.walk(ast.parse(path.read_text(encoding='utf-8-sig'))):
            names=[]
            if isinstance(node,ast.Import):names=[v.name for v in node.names]
            if isinstance(node,ast.ImportFrom):names=[node.module]
            for name in names:
                if name and (Path('scripts')/(name+'.py')).is_file():todo.append(name)
    return included

def build():
    dest=Path('submission/journal')
    out=Path('phase4_final')
    files=dependencies()
    for d in ('fields','extension'):
        files.update(p for p in (out/d).iterdir() if p.suffix in ('.csv','.json','.md'))
    for suffix in ('kwon_*','response_rational.json','response_exact.csv','active_faces.json',
                   'critical.csv','lp_equal.csv','lp_profiles_wide.csv','signed_filter.csv',
                   'signed_mixture.csv','universal_bank.csv','universal_dual.csv'):
        group=list(out.glob('optical_'+suffix))
        assert group,suffix
        files.update(group)
    files.add(out/'KWON_PROTOCOL.md')
    files.update(Path(n) for n in ['pyproject.toml','uv.lock','.python-version'])
    sources={p.as_posix():p.read_bytes() for p in sorted(files)}
    sources['README.md']=(dest/'REPRODUCTION.md').read_bytes()
    data=''.join(sha256(v).hexdigest()+'  '+k+'\n' for k,v in sorted(sources.items()))
    sources['MANIFEST.sha256']=data.encode('utf8')
    with zipfile.ZipFile(dest/'reproduction.zip','w') as z:
        for name,value in sorted(sources.items()):
            z.writestr(zipfile.ZipInfo(name,date_time=(2026,1,1,0,0,0)),value,compress_type=zipfile.ZIP_DEFLATED)
    with zipfile.ZipFile(dest/'reproduction.zip') as z:
        assert z.testzip() is None
        print('release',len(z.namelist()),'files, bytes',(dest/'reproduction.zip').stat().st_size)
    print(sorted(p.name for p in files if p.suffix=='.py'))
if __name__=='__main__':build()
