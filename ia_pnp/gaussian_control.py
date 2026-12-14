"""Compare uncertainty integration with the frozen SWaD data-term functions."""
import json
from pathlib import Path
import sys

import numpy as np
import torch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from swad_pnp.censored import responsibilities
from swad_pnp.censored_numerics import stable_components


SENSORS = ((0.05, 0.02, 0.02), (0.15, 0.12, 0.08))
RHO = 100
N = 6000


def observe(x, sensor, rng):
    sigma, u, e = sensor
    selector = rng.random(x.shape)
    return np.where(selector < u, rng.random(x.shape),
                    np.where(selector < u+e, rng.integers(2, size=x.shape),
                             np.clip(x + sigma*rng.normal(size=x.shape), 0, 1)))


def evidence(y, pilot, sensor):
    sigma, u, e = sensor
    sigma = y.new_tensor(sigma)
    rates = y.new_tensor((u, e))
    log_g, target, _ = stable_components(y, pilot, sigma)
    weight = responsibilities(y, log_g, rates)[0] / sigma.square()
    endpoint = (y == 0) | (y == 1)
    density = (1-u-e)*log_g.exp() + torch.where(endpoint, e/2, u).to(y.dtype)
    return density.log(), weight, weight*target


def main():
    rng = np.random.default_rng(37218)
    torch.set_num_threads(1)
    records = []
    for truth, sensor in enumerate(SENSORS):
        x = rng.choice([0.05, 0.30, 0.75, 0.95], N)
        pilot = torch.from_numpy(np.clip(x + rng.normal(0, 0.1, N), 0, 1))
        y = torch.from_numpy(observe(x, sensor, rng))
        clean = torch.from_numpy(x)
        anchor = np.broadcast_to(np.tile([0.05, 0.5, 0.95], 8), (N, 24))
        cal = torch.from_numpy(observe(anchor, sensor, rng))
        anchor = torch.tensor(anchor, dtype=y.dtype)
        scores = torch.stack([evidence(cal, anchor, h)[0] for h in SENSORS])
        logp, w, wt = [torch.stack(v) for v in zip(*(evidence(y, pilot, h) for h in SENSORS))]
        for samples in (0, 3, 24):
            post = (logp + scores[:, :, :samples].sum(2)).softmax(0)
            plugin = post.argmax(0)
            index = torch.arange(N)
            actions = dict(pilot=pilot, plugin=(wt[plugin, index] + RHO*pilot)/(w[plugin,index]+RHO),
                           integrated=((post*wt).sum(0)+RHO*pilot)/((post*w).sum(0)+RHO),
                           known=(wt[truth]+RHO*pilot)/(w[truth]+RHO))
            actions = {key: a.clamp(0, 1) for key, a in actions.items()}
            losses = {key: (a-clean).square() for key, a in actions.items()}
            diff = losses["integrated"]-losses["plugin"]
            records.append(dict(truth=truth, anchor_samples=samples,
                                mse={key: float(loss.mean()) for key,loss in losses.items()},
                                harm_vs_pilot={key: float((loss>losses["pilot"]+1e-14).double().mean())
                                               for key,loss in losses.items()},
                                delta_mse=float(diff.mean()), paired_se=float(diff.std()/np.sqrt(N)),
                                mean_true_posterior=float(post[truth].mean())))
    path = Path(__file__).with_name("gaussian_results.json")
    path.write_text(json.dumps(dict(seed=37218, trials=N, rho=RHO, records=records),
                               indent=2, allow_nan=False)+"\n", encoding="utf-8")
    print(path)


if __name__ == "__main__":
    main()
