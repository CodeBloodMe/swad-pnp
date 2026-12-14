"""Independent witness evaluation and finite-sample risk bounds for native LOROS."""
import json
from functools import lru_cache

import numpy as np
from scipy.optimize import brentq, minimize_scalar
from scipy.special import erfc
from scipy.stats import norm, poisson

from bounds import EXPOSURE, ROOT, load_calibrations


CAP = 12000
BUDGET = 64
REFERENCE = 10000
SEED = 45019
RUNS = 12000


class DirectSensor:
    """Poisson log PMF and conditional interval probabilities, without sparse kernels."""

    def __init__(self, states):
        self.states = states

    @lru_cache(maxsize=64)
    def native(self, signal, index, half_scales=None):
        state = self.states[index]
        rate = signal + EXPOSURE * state["dark_rate"]
        low = max(0, int(rate - 16 * np.sqrt(rate) - 110))
        high = int(rate + 16 * np.sqrt(rate) + 110)
        counts = np.arange(low, high + 1)
        weight = poisson.pmf(counts, rate)
        tail = poisson.cdf(low - 1, rate) + poisson.sf(high, rate)
        assert tail < 1e-37
        center = counts / state["gain"] + state["bias"]
        sd = np.sqrt(state["read_dn"]**2 - 1/12)
        left_sd, right_sd = half_scales or (sd, sd)
        codes = np.floor(center).astype(int)[:, None] + np.arange(-15, 17)
        left = codes - 0.5 - center[:, None]
        right = left + 1
        a = left / np.where(left < 0, left_sd, right_sd)
        b = right / np.where(right < 0, left_sd, right_sd)
        # Use the survival function on the positive side to avoid subtracting ones.
        root_two = np.sqrt(2)
        mass = np.where(a > 0, erfc(a/root_two)-erfc(b/root_two),
                        erfc(-b/root_two)-erfc(-a/root_two)) / 2
        p = np.bincount(codes.clip(0, 4095).ravel(),
                        weights=(weight[:, None]*mass).ravel(), minlength=4096)
        assert abs(p.sum() - 1) < 1e-9
        return p / p.sum()

    def codes(self, signal, index, bits):
        return self.native(signal, index).reshape(2**bits, -1).sum(axis=1)


def h_squared(p, q):
    return np.sum((np.sqrt(p)-np.sqrt(q))**2)/2


def compare(p, q, n):
    h2 = h_squared(p, q)
    joint_h2 = -np.expm1(n*np.log1p(-h2))
    tv_upper = np.sqrt(joint_h2*(2-joint_h2))
    return float(np.sqrt(joint_h2)), float(tv_upper)


def witness_audit(sensor):
    records = []
    previous = json.loads((ROOT/"bounds.json").read_text())
    for row in previous["records"]:
        for arm in ("known", "unknown"):
            w = row[arm]["witness"]
            i, j = w["states"]
            p = sensor.codes(row["signal"], i, row["bits"])
            q = sensor.codes(w["alternative"], j, row["bits"])
            distance, _ = compare(p, q, row["n"])
            assert abs(w["hellinger"]-distance) < 1e-8
            assert distance < np.sqrt(.1)
            records.append(dict(n=row["n"], bits=row["bits"], anchor=row["signal"],
                                arm=arm, distance=distance,
                                original_distance=w["hellinger"]))
    return records


def search_lower(sensor, anchor, n, known):
    best = None
    for i, first in enumerate(sensor.states):
        p = sensor.codes(anchor, i, 12)
        for j, second in enumerate(sensor.states):
            if known and i != j:
                continue
            match = anchor * second["gain"]/first["gain"]
            width = 8*np.sqrt((anchor+30)/n)
            def risk_bound(other):
                q = sensor.codes(other, j, 12)
                distance, tv = compare(p, q, n)
                return (other-anchor)**2/4 * (1-tv), distance, tv
            cuts = sorted(set(np.clip([match-width, match, match+width, anchor], 0, CAP)))
            for low, high in zip(cuts[:-1], cuts[1:]):
                if high-low < 1e-6:
                    continue
                fit = minimize_scalar(lambda x: -risk_bound(x)[0], bounds=(low, high),
                                      method="bounded", options={"xatol": 0.002})
                for x in (low, fit.x, high):
                    lower, h, tv = risk_bound(x)
                    if best is None or lower > best["mse_lower"]:
                        best = dict(mse_lower=lower, target_pair=[anchor, x], states=[i,j],
                                    h=h, tv_upper=tv)
    return best


def round_and_clip_bounds(states):
    """Uniform code bias relative to the analog mean and read-noise scale."""
    gain_lo = min(s["gain"] for s in states)
    max_bias = max(s["bias"] for s in states)
    rates = [CAP + EXPOSURE*s["dark_rate"] for s in states]
    scales = [np.sqrt(s["read_dn"]**2-1/12) for s in states]
    min_sd,max_sd = min(scales),max(scales)
    # Absolute Fourier-series bound for mean rounding error of a Gaussian.
    a = np.exp(-2*np.pi**2*min_sd**2)
    rounding_bias = a/(np.pi*(1-a))
    # Bound clipping of the rounded value using rails moved inward by half a DN.
    low_z = (min(s["bias"] for s in states)-.5)/max_sd
    low_rms = max_sd*np.sqrt(low_z*norm.pdf(low_z)+norm.sf(low_z))
    high_z = (4094.5-max_bias-15000/gain_lo)/max_sd
    assert high_z > 0
    high_rms = max_sd*np.sqrt(high_z*norm.pdf(high_z)+norm.sf(high_z))
    rate = max(rates)
    tail = poisson.sf(15000,rate)
    tail_second = rate**2*poisson.sf(14998,rate) + rate*poisson.sf(14999,rate)
    high_rms += (max_bias+.5+max_sd)*np.sqrt(tail) + np.sqrt(tail_second)/gain_lo
    return float(rounding_bias+low_rms+high_rms), float(low_rms+high_rms)


def upper_risks(states, n, r, tolerance, reference=REFERENCE):
    """Uniform risk bounds over x in [0,CAP], including the calibration box."""
    gain_lo, gain_hi = min(s["gain"] for s in states), max(s["gain"] for s in states)
    dark = EXPOSURE*max(s["dark_rate"] for s in states)
    biases = [s["bias"] for s in states]
    offset = (min(biases)+max(biases))/2
    bias, clipping_rms = round_and_clip_bounds(states)
    sd = max(np.sqrt(s["read_dn"]**2-1/12) for s in states)

    def variance_bound(max_signal):
        return (np.sqrt((max_signal+dark)/gain_lo**2+sd**2) + .5+clipping_rms)**2

    if r == 0:
        oracle_e_variance = (np.sqrt(CAP+dark+(gain_hi*sd)**2)
                             + gain_hi*(.5+clipping_rms))**2
        return dict(oracle_mse_upper=float(oracle_e_variance/n+(gain_hi*bias)**2))
    if reference*(1+tolerance)>CAP:
        raise ValueError("The reference exceeds the calibrated model range")
    base_bias = (max(biases)-min(biases))/2 + dark/gain_lo + bias
    scene_error = np.sqrt(variance_bound(CAP)/(n-r) + base_bias**2)
    ref_error = np.sqrt(variance_bound(reference*(1+tolerance))/r
                        + (base_bias+reference*tolerance/gain_lo)**2)
    return dict(r=r, tolerance=tolerance, reference=reference,
                mse_upper=float((gain_hi*(scene_error+(CAP/reference)*ref_error))**2),
                offset_dn=offset)


def simulate(states):
    rng = np.random.default_rng(SEED)
    cases = []
    gain = np.array([s["gain"] for s in states])
    offset = np.array([s["bias"] for s in states])
    dark = np.array([EXPOSURE*s["dark_rate"] for s in states])
    nominal_gain = np.median(gain)
    baseline_offset = (offset.min()+offset.max())/2
    denominator_limits = (REFERENCE/gain.max(), REFERENCE/gain.min())
    for k,s in enumerate(states):
        for x in (64.,1024.,8192.,12000.):
            k_scene = rng.poisson(x+dark[k], (RUNS,BUDGET))
            sd = np.sqrt(s["read_dn"]**2 - 1/12)
            y = np.rint(offset[k]+k_scene/gain[k]+sd*rng.standard_normal(k_scene.shape)).clip(0,4095)
            k_ref = rng.poisson(REFERENCE+dark[k], (RUNS,32))
            z = np.rint(offset[k]+k_ref/gain[k]+sd*rng.standard_normal(k_ref.shape)).clip(0,4095)
            mean = y.mean(axis=1)
            actions = dict(oracle=gain[k]*(mean-offset[k])-dark[k],
                           nominal=nominal_gain*(mean-baseline_offset)-np.median(dark))
            for r in (8,16,24,32):
                den = (z[:,:r].mean(axis=1)-baseline_offset).clip(*denominator_limits)
                actions[f"reference_{r}"] = REFERENCE*(y[:,:BUDGET-r].mean(axis=1)-baseline_offset)/den
            losses = {name:(est.clip(0,CAP)-x)**2 for name,est in actions.items()}
            cases.append(dict(state=s["run"], signal=x, methods={name:dict(
                mse=float(loss.mean()), se=float(loss.std(ddof=1)/np.sqrt(RUNS)),
                paired_difference_nominal=float((loss-losses["nominal"]).mean()),
                paired_se=float((loss-losses["nominal"]).std(ddof=1)/np.sqrt(RUNS)))
                for name,loss in losses.items()}))
    return cases


def main():
    states, _ = load_calibrations()
    sensor = DirectSensor(states)
    audit = witness_audit(sensor)
    witnesses = [dict(n=n, known=known, **search_lower(sensor, 8192, n, known))
                 for n in (16,64,256,1024) for known in (True,False)]
    oracle = upper_risks(states,BUDGET,0,0)
    refs = [upper_risks(states,BUDGET,r,t) for r in (8,16,24,32)
            for t in (0,.002,.005,.01,.02)]
    floor, = [w["mse_lower"] for w in witnesses if w["n"]==BUDGET and not w["known"]]
    crossings = {str(r):brentq(lambda e: upper_risks(states,BUDGET,r,e)["mse_upper"]-floor,
                              0,.02) for r in (8,16,24,32)}
    dark_range = max(s["dark_rate"] for s in states)-min(s["dark_rate"] for s in states)
    cases = simulate(states)
    payload = dict(seed=SEED, trials=RUNS, budget=BUDGET, target_interval=[0,CAP],
                   witness_audit=audit, witnesses=witnesses, oracle=oracle,
                   reference_upper_bounds=refs, simulation=cases,
                   bound_crossings=crossings, round_clip_bounds=round_and_clip_bounds(states),
                   exact_dark_current_alias_e=EXPOSURE*dark_range,
                   exact_dark_current_mse_floor=(EXPOSURE*dark_range/2)**2)
    (ROOT/"risk_study.json").write_text(json.dumps(payload,indent=2,allow_nan=False)+"\n",
                                       encoding="utf-8")
    print(oracle)
    print([w for w in witnesses if w["n"]==64])
    print([row for row in refs if row["r"] in (8,16)])


if __name__ == "__main__":
    main()
