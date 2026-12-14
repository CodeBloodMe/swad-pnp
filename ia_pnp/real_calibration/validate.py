"""Independent CDF sums, nested-code checks and a tighter search at the bright level."""
import json
import platform

import numpy as np
import scipy
from scipy.special import ndtr
from scipy.stats import poisson

from bounds import EXPOSURE, ROOT, SIGNALS, Model, load_calibrations, radii


def main():
    states,_=load_calibrations()
    model=Model(states)
    max_error=0.
    for h in SIGNALS:
        for i,s in enumerate(states):
            mean=h+EXPOSURE*s["dark_rate"]
            k=np.arange(max(0,int(poisson.ppf(1e-15,mean))),int(poisson.isf(1e-15,mean))+1)
            weights=poisson.pmf(k,mean)
            sd=np.sqrt(s["read_dn"]**2-1/12)
            for bits in (8,10,12):
                step=2**(12-bits)
                center=int((s["bias"]+h/s["gain"])/step)
                bins=np.unique(np.clip(center+np.arange(-15,16),0,2**bits-2))
                cuts=(bins+1)*step-.5
                reference=weights@ndtr((cuts[None,:]-s["bias"]-k[:,None]/s["gain"])/sd)
                actual=model.codes(h,bits)[i].cumsum()[bins]
                max_error=max(max_error,float(np.max(abs(reference-actual))))
    assert max_error<1e-9
    finite=json.loads((ROOT/"bounds.json").read_text())["records"]
    boxes=json.loads((ROOT/"box_bounds.json").read_text())["records"]
    for r in boxes:
        f,=[s for s in finite if (s["n"],s["bits"],s["signal"])==(64,r["bits"],r["signal"])]
        for name in ("known","unknown"):
            assert r[name][0]<=f[name]["lower"]<=f[name]["upper"]<=r[name][1]
    refined={}
    for u,key in ((False,"known"),(True,"unknown")):
        check=radii(model,8192,12,64,u,tolerance=.004)
        coarse=next(s[key] for s in finite if (s["n"],s["bits"],s["signal"])==(64,12,8192))
        assert coarse["lower"]<=check["lower"]<=check["upper"]<=coarse["upper"]
        refined[key]=check
    output=dict(python=platform.python_version(),numpy=np.__version__,scipy=scipy.__version__,
                maximum_independent_cdf_error=max_error,refined_bright=refined,
                continuous_bounds_nested=True)
    (ROOT/"validation.json").write_text(json.dumps(output,indent=2)+"\n",encoding="utf-8")


if __name__=="__main__":
    main()
