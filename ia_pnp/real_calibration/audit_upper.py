"""Recheck upper exclusions with direct probability sums."""
import json

import numpy as np

from bounds import EXPOSURE, MAX_SIGNAL, ROOT, load_calibrations
from risk_study import DirectSensor, compare


ALLOWANCE = 1e-5
MARGIN = 1e-8
THRESHOLD = np.sqrt(.1)


def finite_check(sensor, anchor, bits, n, known, radius):
    base = [sensor.codes(anchor, j, bits) for j in range(len(sensor.states))]
    examined = 0
    for i,p in enumerate(base):
        cdf = np.cumsum(p)
        cut = np.searchsorted(cdf, .5)
        reduced = np.array([cdf[cut], 1-cdf[cut]])
        for j,state in enumerate(sensor.states):
            if known and i!=j:
                continue
            dark = EXPOSURE*state["dark_rate"]
            for side in (-1,1):
                limit = anchor if side<0 else MAX_SIGNAL-anchor
                start = radius + ALLOWANCE
                if start >= limit:
                    continue
                end = start
                while end < limit:
                    mass = float(np.clip(sensor.codes(anchor+side*end,j,bits)[:cut+1].sum(),0,1))
                    binary = np.array([mass,1-mass])
                    if ((reduced[0]-mass)*side>0 and
                            compare(reduced,binary,n)[0]>THRESHOLD+MARGIN):
                        break
                    end = min(limit, 1.4*end+.03)
                stack = [(start,end)]
                while stack:
                    lo,hi = stack.pop()
                    center = anchor+side*(lo+hi)/2
                    observed = compare(p,sensor.codes(center,j,bits),n)[0]
                    endpoints = np.array([anchor+side*lo,anchor+side*hi])+dark
                    diff = np.max(abs(np.sqrt(endpoints)-np.sqrt(center+dark)))
                    movement = np.sqrt(-np.expm1(-n*diff**2/2))
                    examined += 1
                    if observed-movement>THRESHOLD+MARGIN:
                        continue
                    if hi-lo<1e-5:
                        raise ValueError((anchor,bits,n,known,radius,side,i,j,lo,hi,observed))
                    stack.extend([(lo,(lo+hi)/2),((lo+hi)/2,hi)])
    return examined


def continuous_check(states, rows, cells):
    lo,hi = min(s["gain"] for s in states),max(s["gain"] for s in states)
    cut = np.linspace(lo,hi,cells+1)
    variances = [np.sqrt(s["read_dn"]**2-1/12) for s in states]
    sd_lo,sd_hi = min(variances),max(variances)
    fields = ("bias","read_dn","dark_rate")
    records = []
    for i,(glo,ghi) in enumerate([(lo,hi), *zip(cut[:-1],cut[1:])]):
        low = dict(gain=ghi, **{key:min(s[key] for s in states) for key in fields})
        high = dict(gain=glo, **{key:max(s[key] for s in states) for key in fields})
        model = DirectSensor([low,high])
        scales = [(sd_hi,sd_lo),(sd_lo,sd_hi)]
        arm = "unknown" if i==0 else "known"
        for row in rows:
            x,bits = row["signal"],row["bits"]
            radius = row[arm][1]+ALLOWANCE
            limits = []
            for side in (-1,1):
                pi = int(side>0)
                p = model.native(x,pi,scales[pi]).reshape(2**bits,-1).sum(axis=1)
                alt = x+side*radius
                if alt<0 or alt>MAX_SIGNAL:
                    continue
                q = model.native(alt,1-pi,scales[1-pi]).reshape(2**bits,-1).sum(axis=1)
                coordinate = side*np.arange(len(p))
                p_mu,q_mu = coordinate@p,coordinate@q
                spread = ((coordinate-p_mu)**2)@p + ((coordinate-q_mu)**2)@q
                slope = max(0,(q_mu-p_mu)/spread)
                t = np.exp(np.clip(slope*(coordinate-p_mu),-3,3))
                limits.append(float(np.sqrt((p@t)*(q@(1/t)))))
            ceiling = max(limits, default=0.)
            if ceiling+MARGIN>=.9**(1/64):
                raise ValueError((i,x,bits,arm,ceiling))
            records.append(dict(gain_cell=i,signal=x,bits=bits,arm=arm,affinity_ceiling=ceiling))
        model.native.cache_clear()
    return records


def main():
    states,_ = load_calibrations()
    sensor = DirectSensor(states)
    saved = json.loads((ROOT/"bounds.json").read_text())
    records = []
    for row in saved["records"]:
        for arm in ("known","unknown"):
            radius = row[arm]["upper"]
            nodes = finite_check(sensor,row["signal"],row["bits"],row["n"],arm=="known",radius)
            records.append(dict(signal=row["signal"],bits=row["bits"],n=row["n"],arm=arm,
                                audited_upper=radius+ALLOWANCE,intervals=nodes))
    box = json.loads((ROOT/"box_bounds.json").read_text())
    continuous = continuous_check(states,box["records"],box["gain_cells"])
    output = dict(radius_allowance=ALLOWANCE,finite=records,continuous=continuous)
    (ROOT/"upper_audit.json").write_text(json.dumps(output,indent=2)+"\n",encoding="utf-8")
    print(len(records), "finite upper checks and", len(continuous), "envelope checks")


if __name__ == "__main__":
    main()
