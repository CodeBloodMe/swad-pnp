"""Recompile the budget reduction, geometry and counting lemmas in a clean directory."""
from pathlib import Path
import hashlib, json, os, re, subprocess, tempfile
here=Path(__file__).resolve().parent
env=os.environ.copy()
def run(*args):
    result=subprocess.run(['lean',*args],cwd=here,env=env,text=True,encoding='utf-8',
                          stdout=subprocess.PIPE,stderr=subprocess.STDOUT)
    if result.returncode:print(result.stdout)
    result.check_returncode()
    assert 'warning:' not in result.stdout
    return result.stdout
version=run('--version').strip()
assert '4.19.0,' in version
report=dict(lean=version,hashes={},dependencies={})
for name in ['Optical','OpticalSite','OpticalBudget']:
    src=(here/(name+'.lean')).read_text(encoding='utf-8-sig')
    assert not re.search(r'\b(sorry|admit|axiom|unsafe|native_decide)\b',src)
    report['hashes'][name]=hashlib.sha256(src.encode()).hexdigest()
with tempfile.TemporaryDirectory() as folder:
    env['LEAN_PATH']=folder
    run('-o',str(Path(folder)/'Optical.olean'),'Optical.lean')
    log=run('OpticalSite.lean')+'\n'+run('OpticalBudget.lean')
    print(log)
for name in ['geometry','siteSurvival','anySide','Budget.common','Budget.cutoff']:
    line,=[v for v in log.splitlines() if v.startswith("'Optical."+name+"' ")]
    deps=[] if line.endswith('does not depend on any axioms') else re.search(r'axioms: \[(.*)\]',line)[1].split(', ')
    assert set(deps)<={'propext','Classical.choice','Quot.sound'}
    report['dependencies'][name]=deps
(here/'site_checked.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8',newline='\n')
