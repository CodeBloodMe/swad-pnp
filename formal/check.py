"""Recompile from source and check the printed dependencies of the named results."""
from pathlib import Path
import hashlib
import json
import re
import subprocess

here = Path(__file__).resolve().parent
src = here / 'Optical.lean'
text = src.read_text(encoding='utf-8-sig').replace('\r\n','\n')
if re.search(r'\b(sorry|admit|axiom|native_decide|unsafe)\b',text):
    raise RuntimeError('unexpected proof escape or declaration')
def lean(*args):
    proc = subprocess.run(['lean',*args],cwd=here,encoding='utf-8',
                          stdout=subprocess.PIPE,stderr=subprocess.STDOUT)
    print(proc.stdout,end='')
    proc.check_returncode()
    return proc.stdout
version = lean('--version')
if 'version 4.19.0,' not in version:
    raise RuntimeError('use the pinned Lean version')
log = lean('Optical.lean')
if 'warning:' in log:
    raise RuntimeError('compiler warnings')
results = {}
for name in ('seven','capacity','survive','four','protection','linear'):
    prefix = "'Optical."+name+"' "
    line, = [s for s in log.splitlines() if s.startswith(prefix)]
    tail = line[len(prefix):]
    if tail == 'does not depend on any axioms':
        deps = []
    else:
        deps = re.fullmatch(r'depends on axioms: \[(.*)\]',tail).group(1).split(', ')
    if set(deps)-{'propext','Classical.choice','Quot.sound'}:
        raise RuntimeError(line)
    results[name] = deps
report = dict(lean='4.19.0', sha256_lf=hashlib.sha256(text.encode()).hexdigest(),
              dependencies=results, scope='Conditional endpoint stability. See README for hypotheses.')
(here/'checked.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')
