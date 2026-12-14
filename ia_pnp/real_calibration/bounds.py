"""Compute matched continuous-intensity Hellinger moduli for measured calibrations."""
import csv
import hashlib
import json
from functools import lru_cache
from pathlib import Path

import numpy as np
from scipy.special import ndtr
from scipy.sparse import csr_matrix
from scipy.stats import poisson


ROOT = Path(__file__).resolve().parent
DATA = ROOT / "data"
MAX_SIGNAL = 12000
EXPOSURE = 0.010
TARGET = np.sqrt(0.1)
MARGIN = 2e-6
RESOLUTION = 0.02
SIGNALS = (64, 1024, 8192)


def read_rows(path):
    with path.open(encoding="utf-8-sig", newline="") as stream:
        return list(csv.DictReader(stream))


def load_calibrations():
    manifest = json.loads((DATA/"manifest.json").read_text())
    for entry in manifest["members"]:
        assert hashlib.sha256((DATA/entry["local"]).read_bytes()).hexdigest() == entry["sha256"]
    states, checks = [], []
    for path in sorted(DATA.glob("*_derived_properties.csv")):
        run = path.name.removesuffix("_derived_properties.csv")
        row, = [r for r in read_rows(path) if r["camera"].startswith("Camera 3:")]
        gain, bias, noise, dark = [float(row[k]) for k in
                                   ("k_adc", "bias_dn", "read_noise_dn", "dark_current_e")]
        states.append(dict(run=run, gain=gain, bias=bias, read_dn=noise, dark_rate=dark))
        # Check the published fit against measured points in its linear working range.
        ptc = read_rows(DATA/f"{run}_3_550_ptc.csv")
        selected = [r for r in ptc if 0.05*float(row["full_well_dn"]) <=
                    float(r["mean"]) <= 0.95*float(row["full_well_dn"])]
        ratios = [float(r["std_rs"])**2/(noise**2+float(r["mean"])/gain) for r in selected]
        dtc = read_rows(DATA/f"{run}_3_550_dtc.csv")
        short = [float(r["mean"]) for r in dtc if float(r["exposure"]) <= EXPOSURE]
        checks.append(dict(run=run, ptc_points=len(selected), dtc_short_points=len(short),
                           variance_ratio_p10_p50_p90=np.quantile(ratios,[.1,.5,.9]).tolist(),
                           short_dark_median_dn=float(np.median(short)), fitted_bias_dn=bias))
    assert len(states) == 4
    return states, checks


def make_kernel(state):
    # Rows condition on electron count. Combine all clamped codes at each ADC rail.
    counts = np.arange(MAX_SIGNAL + 1600)
    center = state["bias"] + counts / state["gain"]
    sd = np.sqrt(state["read_dn"]**2 - 1/12)
    left_sd, right_sd = state.get("half_scales",(sd,sd))
    offsets = np.arange(-14, 16)
    bins = np.floor(center).astype(int)[:, None] + offsets
    offset = bins - center[:, None]
    left, right = offset-.5, offset+.5
    mass = (ndtr(right/np.where(right<0,left_sd,right_sd)) -
            ndtr(left/np.where(left<0,left_sd,right_sd)))
    kernel = csr_matrix((mass.ravel(), np.clip(bins,0,4095).ravel(),
                         np.arange(len(counts)+1)*len(offsets)), shape=(len(counts),4096))
    assert np.max(abs(np.asarray(kernel.sum(axis=1)).ravel() - 1)) < 1e-14
    return kernel


class Model:
    def __init__(self, states):
        self.states = states
        self.kernels = [make_kernel(s) for s in states]
        self.max_tail = 0.0

    @lru_cache(maxsize=256)
    def native(self, signal):
        pmfs = []
        for state, kernel in zip(self.states, self.kernels):
            mean = signal*state.get("signal_scale",1.) + EXPOSURE*state["dark_rate"]
            width = int(np.ceil(12*np.sqrt(mean)+80))
            mode = int(mean)
            lo, hi = max(0,mode-width), mode+width
            assert hi < kernel.shape[0]
            k = np.arange(lo, hi+1)
            # Stable mode-centred recurrence, avoiding factorial cancellation.
            p = np.ones(len(k))
            p[mode-lo+1:] = np.cumprod(mean/k[mode-lo+1:])
            p[:mode-lo] = np.cumprod(k[1:mode-lo+1][::-1]/mean)[::-1]
            tail = poisson.cdf(lo-1,mean) + poisson.sf(hi,mean)
            self.max_tail = max(self.max_tail, float(tail))
            assert tail < 1e-23
            pmf = kernel[lo:hi+1].T @ (p/p.sum())
            pmfs.append(pmf/pmf.sum())
        return np.array(pmfs)

    def codes(self, signal, bits):
        return self.native(signal).reshape(len(self.states), 2**bits, -1).sum(axis=2)


def product_distance(squared_single, n):
    a = np.clip(squared_single, 0, 1)
    with np.errstate(divide="ignore"):
        return np.sqrt(-np.expm1(n*np.log1p(-a)))


def radii(model, anchor, bits, n, unknown, tolerance=RESOLUTION):
    base = model.codes(anchor,bits)
    root = np.sqrt(base)
    cdf = base.cumsum(axis=1)
    medians = (cdf >= .5).argmax(axis=1)
    base_binary = cdf[np.arange(len(base)), medians][:,None]
    allowed = np.ones((len(base),len(base)),bool) if unknown else np.eye(len(base),dtype=bool)

    def distance(signal):
        other = np.sqrt(model.codes(signal,bits))
        squared = .5*((root[:,None,:]-other[None,:,:])**2).sum(axis=2)
        d = np.where(allowed, product_distance(squared,n), np.inf)
        ij = np.unravel_index(d.argmin(),d.shape)
        return float(d[ij]), list(map(int,ij))

    best, upper, witness = 0., 0., None
    for direction in (-1,1):
        limit = anchor if direction < 0 else MAX_SIGNAL-anchor
        end = min(limit,1.)
        # A binary threshold per reference state excludes every more distant
        # radiance on this side, by stochastic increase in the Poisson mean.
        while end < limit:
            p = model.codes(anchor+direction*end,bits).cumsum(axis=1)[:,medians].T.clip(0,1)
            h2 = .5*((np.sqrt(base_binary)-np.sqrt(p))**2+
                     (np.sqrt(1-base_binary)-np.sqrt(1-p))**2)
            separated = ((base_binary-p)*direction >= 0) & (product_distance(h2,n)>TARGET+MARGIN)
            if np.all(separated[allowed]):
                break
            end = min(limit,2*end)
        stack = [(0.,end)]
        while stack:
            lo,hi = stack.pop()
            if hi <= best:
                continue
            mid = .5*(lo+hi)
            x = anchor+direction*mid
            dist, ids = distance(x)
            if dist <= TARGET-MARGIN and mid > best:
                best, witness = mid, dict(alternative=x, states=ids, hellinger=dist)
            dx = max(abs(np.sqrt(x)-np.sqrt(anchor+direction*d)) for d in (lo,hi))
            max_scale = max(s.get("signal_scale",1.) for s in model.states)
            envelope = np.sqrt(-np.expm1(-n*max_scale*dx**2/2))
            if dist-envelope > TARGET+MARGIN:
                continue
            if hi-lo <= tolerance:
                upper = max(upper,hi)
            else:
                stack.extend([(lo,mid),(mid,hi)])
    assert witness is not None
    return dict(lower=best, upper=max(best,upper), witness=witness)


def main():
    states, checks = load_calibrations()
    model = Model(states)
    records = []
    for n,bits in ((64,12),(64,10),(64,8),(1,12)):
        for x in SIGNALS:
            known, unknown = [radii(model,x,bits,n,u) for u in (False,True)]
            extra = [max(0.,unknown["lower"]-known["upper"]),
                     unknown["upper"]-known["lower"]]
            assert 0 <= extra[0] <= extra[1] and extra[1]-extra[0] < .15
            records.append(dict(n=n,bits=bits,signal=x,known=known,unknown=unknown,extra=extra))
            print(n,bits,x,extra,flush=True)
    output = dict(states=states, calibration_checks=checks, natively_measured_bits=12,
                  exposure_seconds=EXPOSURE, threshold_squared=.1, max_signal=MAX_SIGNAL,
                  search_cell_electrons=RESOLUTION, distance_margin=MARGIN,
                  max_poisson_tail=model.max_tail, records=records)
    (ROOT/"bounds.json").write_text(json.dumps(output,indent=2,allow_nan=False)+"\n",encoding="utf-8")


if __name__ == "__main__":
    main()
