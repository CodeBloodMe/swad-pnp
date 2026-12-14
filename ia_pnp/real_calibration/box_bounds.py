"""Continuous calibration envelope, bounded using stochastic order and affinities."""
import json
import numpy as np

from bounds import ROOT, MAX_SIGNAL, SIGNALS, Model, load_calibrations


N = 64
PARTITIONS = 16
TARGET_AFFINITY = .9**(1/N)


def bounding_model(states, gain_lo, gain_hi):
    scales = np.sqrt(np.array([s["read_dn"] for s in states])**2-1/12)
    # Share Poisson arrivals and standard normal. Negative and positive halves
    # need different multipliers in the stochastic lower/upper random variables.
    endpoints = []
    for lower in (True,False):
        extreme = min if lower else max
        half = (max(scales),min(scales)) if lower else (min(scales),max(scales))
        endpoints.append(dict(gain=gain_hi if lower else gain_lo,
                              bias=extreme(s["bias"] for s in states),
                              dark_rate=extreme(s["dark_rate"] for s in states),
                              read_dn=states[0]["read_dn"],half_scales=half))
    return Model(endpoints)


def upper_radius(model,x,direction,bits):
    # For increasing signal, use the largest possible reference output and
    # smallest possible alternative. Reverse order for decreasing signal.
    index = int(direction>0)
    p = model.codes(x,bits)[index]
    y = direction*np.arange(len(p),dtype=float)
    mu = p@y
    centered = y-mu
    var = p@(centered**2)
    def excluded(delta):
        q = model.codes(x+direction*delta,bits)[1-index]
        separation = q@centered
        if separation<=0:
            return False
        altvar = q@((centered-separation)**2)
        slope = separation/(var+altvar)
        t = np.exp(np.clip(slope*centered,-3,3))
        # Monotone bounded t and inverse t control the affinity of EVERY pair.
        a_upper = np.sqrt((p@t)*(q@(1/t)))
        return a_upper+1e-9 < TARGET_AFFINITY
    limit = x if direction<0 else MAX_SIGNAL-x
    lo,hi = 0., min(1.,float(limit))
    while hi<limit and not excluded(hi):
        hi = min(limit,2*hi)
    if not excluded(hi):
        return limit
    while hi-lo>.05:
        mid=(hi+lo)/2
        if excluded(mid):
            hi=mid
        else:
            lo=mid
    return hi


def main():
    states,_ = load_calibrations()
    finite=json.loads((ROOT/"bounds.json").read_text())
    ref={(r["bits"],r["signal"]):r for r in finite["records"] if r["n"]==N}
    gains=[s["gain"] for s in states]
    cuts=np.linspace(min(gains),max(gains),PARTITIONS+1)
    rows={key:dict(known_upper=0.) for key in ref}
    for cell,(low,high) in enumerate([(min(gains),max(gains)),*zip(cuts[:-1],cuts[1:])]):
        model=bounding_model(states,low,high)
        for (bits,x),r in rows.items():
            radius=max(upper_radius(model,x,side,bits) for side in (-1,1))
            if cell==0:
                r["unknown_upper"]=radius
            else:
                r["known_upper"]=max(r["known_upper"],radius)
        model.native.cache_clear()
    records=[]
    for (bits,x),r in rows.items():
        k=ref[bits,x]["known"]["lower"]
        u=ref[bits,x]["unknown"]["lower"]
        assert k<=r["known_upper"] and u<=r["unknown_upper"]
        extra=[max(0,u-r["known_upper"]),r["unknown_upper"]-k]
        records.append(dict(bits=bits,signal=x,known=[k,r["known_upper"]],
                            unknown=[u,r["unknown_upper"]],extra=extra))
        print(bits,x,extra)
    (ROOT/"box_bounds.json").write_text(json.dumps(dict(n=N,gain_cells=PARTITIONS,
        records=records),indent=2,allow_nan=False)+"\n",encoding="utf-8")


if __name__=="__main__":
    main()
