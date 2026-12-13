"""Endpoint discrimination, dev-only residual calibration and reliability bins."""
import numpy as np
from scipy.optimize import minimize
from scipy.special import expit
from scipy.stats import rankdata

RESIDUAL_BINS = 240
PROBABILITY_BINS = 100
SCORE_METHODS = ("posterior", "residual", "smooth_irls", "road", "gated_road", "inlier_only")


def probability_counts(probability, labels, bins=PROBABILITY_BINS):
    index = np.minimum((probability * bins).astype(int), bins - 1)
    return np.stack([np.bincount(index, minlength=bins),
                     np.bincount(index, weights=labels, minlength=bins),
                     np.bincount(index, weights=probability, minlength=bins)])


def residual_counts(residual, labels):
    index = np.minimum((residual * 20).astype(int), RESIDUAL_BINS - 1)
    return np.stack([np.bincount(index, minlength=RESIDUAL_BINS),
                     np.bincount(index, weights=labels, minlength=RESIDUAL_BINS)])


def calibrate_residual(counts):
    center = (np.arange(RESIDUAL_BINS) + .5) / 20
    n, events = counts
    if not 0 < events.sum() < n.sum():
        raise ValueError("Calibration requires examples of both classes")

    def cost(theta):
        logits = theta[0] + theta[1] * center
        difference = n * expit(logits) - events
        loss = np.sum(n * np.logaddexp(0., logits) - events * logits)
        return loss / n.sum(), np.array([difference.sum(), difference @ center]) / n.sum()

    result = minimize(cost, [-3., 1.], jac=True, method="L-BFGS-B",
                      bounds=[(None, None), (0, None)])
    if not result.success:
        raise RuntimeError(result.message)
    return result.x


def best_f1_threshold(counts):
    n, events = counts[:2]
    predicted = np.cumsum(n[::-1])[::-1]
    tp = np.cumsum(events[::-1])[::-1]
    score = 2 * tp / np.maximum(predicted + events.sum(), 1)
    best = np.flatnonzero(score == score.max())[-1]
    return float(best / len(n))


def optional_ratio(numerator, denominator):
    return float(numerator / denominator) if denominator else None


def score_metrics(scores, probability, labels, threshold, hard=None):
    """Exact tie-aware ROC AUC and noninterpolated average precision."""
    positives = int(labels.sum())
    negatives = len(labels) - positives
    if positives and negatives:
        ranks = rankdata(scores)
        auc = (ranks[labels].sum() - positives * (positives + 1) / 2) / (positives * negatives)
        order = np.argsort(scores)[::-1]
        cutoff = np.r_[np.flatnonzero(np.diff(scores[order])), len(order) - 1]
        cumulative = labels[order].cumsum()[cutoff]
        ap = np.sum(np.diff(np.r_[0, cumulative]) * cumulative / (cutoff + 1)) / positives
    else:
        auc = ap = None
    if hard is None:
        hard = probability >= threshold
    tp, fp = int((hard & labels).sum()), int((hard & ~labels).sum())
    return dict(n=len(labels), positives=positives, tp=tp, fp=fp, tn=negatives - fp,
                fn=positives - tp, auc=auc, average_precision=ap,
                precision=optional_ratio(tp, tp + fp), recall=optional_ratio(tp, positives),
                f1=optional_ratio(2 * tp, tp + fp + positives),
                brier=float(np.mean((probability - labels)**2)) if probability is not None else None)
