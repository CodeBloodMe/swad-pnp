"""Verify algebraic links to residual ranking and Cho et al.'s interior weights."""
import argparse
import json
from pathlib import Path

import torch

from swad_pnp.censored import components, responsibilities


def ranking_metrics(scores, labels):
    order = torch.argsort(scores, descending=True)
    ordered_labels = labels[order]
    positive = int(ordered_labels.sum())
    negative = len(labels) - positive
    cumulative_positive = ordered_labels.cumsum(0)
    cumulative_negative = (~ordered_labels).cumsum(0)
    precision = cumulative_positive / torch.arange(1, len(labels) + 1, dtype=torch.float64)
    auc = 1 - float(cumulative_negative[ordered_labels].sum()) / (positive * negative)
    ap = float(precision[ordered_labels].mean())
    return dict(auroc=auc, average_precision=ap)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    torch.set_num_threads(1)
    rng = torch.Generator().manual_seed(17341)
    dtype = torch.float64
    n = 65_536
    mean = torch.rand(n, generator=rng, dtype=dtype)
    sigma = (.01 + .04 * mean).sqrt()
    noise = torch.randn(n, generator=rng, dtype=dtype)
    rate = .08
    replacement = torch.rand(n, generator=rng, dtype=dtype) < rate
    value = (torch.rand(n, generator=rng, dtype=dtype) >= .5).to(dtype)
    observation = torch.where(replacement, value, (mean + sigma * noise).clamp(0, 1))
    endpoint = (observation == 0) | (observation == 1)
    y, mu, s = observation[endpoint], mean[endpoint], sigma[endpoint]
    evidence, _ = components(y, mu, s)
    end_rate = y.new_tensor(rate)
    odds = (end_rate / 2).log() - (1 - end_rate).log() - evidence
    residual = (y - mu).abs() / s
    assert torch.equal(odds.argsort(), residual.argsort())
    score = responsibilities(y, evidence, y.new_tensor([0, rate]))[2]
    torch.testing.assert_close(score, odds.sigmoid(), rtol=1e-12, atol=1e-15)
    posterior_metrics = ranking_metrics(odds, replacement[endpoint])
    residual_metrics = ranking_metrics(residual, replacement[endpoint])
    assert posterior_metrics == residual_metrics

    # Cho et al., Eq. (15), with unit dynamic range and fixed in-range mean.
    interior = ~endpoint
    y, mu = observation[interior], mean[interior]
    s = torch.full_like(y, .11)
    evidence, _ = components(y, mu, s)
    ours = responsibilities(y, evidence, y.new_tensor([rate, 0]))[0]
    g = torch.exp(-.5 * ((y - mu) / s).square()) / (s * (2 * torch.pi)**.5)
    cho = (1 - rate) * g / ((1 - rate) * g + rate)
    torch.testing.assert_close(ours, cho, rtol=1e-12, atol=1e-15)
    result = dict(seed=17341, sample_count=n, endpoint_count=int(endpoint.sum()),
                  endpoint_replacement_count=int(replacement[endpoint].sum()),
                  exact_endpoint_rank_agreement=True,
                  posterior_log_odds=posterior_metrics, standardized_residual=residual_metrics,
                  interior_count=int(interior.sum()),
                  max_interior_weight_difference=float((ours - cho).abs().max()))
    with args.output.open("x", encoding="utf-8") as f:
        json.dump(result, f, indent=2)
    print(json.dumps(result))


if __name__ == "__main__":
    main()
