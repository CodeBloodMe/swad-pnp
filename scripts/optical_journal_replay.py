"""Replay camera and odd-grid witnesses from released tables. No science images or optimizer needed."""
from optical_caps import P, rows, json, grid, np
from optical_field_results import load
from optical_restricted import verify
from optical_journal_check import report

def main():
    report()
    v=grid()
    for split in ('cal','test'):
        load(split,v)
    verify(v,rows(P/'restricted.csv'),json.loads((P/'restricted_proofs.json').read_text()))
    library,odd=np.split(v,2)
    filters,examples=[],[]
    for row in rows(P.parent/'optical_lp_profiles_wide.csv'):
        values=np.array([float(row['x'+str(i)]) for i in range(8)])
        if row['rule']=='dual':
            assert min(values)>=0
            filters.append(values)
        elif row['rule']=='sample':
            examples.append(library[int(row['id'])])
        else:
            assert row['rule']=='mixture'
            z=[s.split('=') for s in row['id'].split()]
            p=np.array([float(t) for _,t in z])
            assert p.min()>=0 and abs(p.sum()-1)<1e-12
            x=(p/p.sum())@library[[int(i) for i,_ in z]]
            assert abs(x-values).max()<1e-10
            examples.append(x)
    w=np.stack(filters)
    def bound(a):
        return np.concatenate([(a[i:i+1024]@w.T).min(1) for i in range(0,len(a),1024)])
    assert bound(library).min()>=1-1e-12
    high=bound(odd)
    for guard,expected in [(0,200),(.025,50)]:
        reject=high*np.exp(guard)<1-1e-9
        assert reject.sum()==expected
        remaining=odd[~reject]*np.exp(guard)
        for x in examples:
            remaining=remaining[~(x<=remaining+1e-12).all(1)]
            if not len(remaining):break
        assert len(remaining)==0
        print('odd node transfer',guard,expected,'unresolved',len(remaining))
if __name__=='__main__':main()
