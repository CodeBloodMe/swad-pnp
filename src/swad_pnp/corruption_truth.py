"""Derive evaluation labels without altering the versioned corruption streams."""
from dataclasses import dataclass
from enum import IntEnum

import torch

from .simulation import Corruption


class Component(IntEnum):
    MISSING = 0
    INLIER = 1
    CLIPPED = 2
    ENDPOINT_REPLACEMENT = 3
    UNIFORM_REPLACEMENT = 4


@dataclass(frozen=True)
class CorruptionTruth:
    component: torch.Tensor
    pre_clipping: torch.Tensor
    variance: torch.Tensor
    nominal_replacement_rates: tuple[float, float]  # Uniform, endpoint.


def corruption_truth(draw: Corruption, impulse_mode: str, impulse_rate: float) -> CorruptionTruth:
    """Label the final event, with missingness taking precedence over replacement."""
    replacement = {"sp": Component.ENDPOINT_REPLACEMENT, "rand": Component.UNIFORM_REPLACEMENT}[impulse_mode]
    labels = torch.full_like(draw.observation, Component.INLIER, dtype=torch.uint8)
    labels[draw.clipped] = Component.CLIPPED
    labels[draw.impulse] = replacement
    labels.masked_fill_(~draw.observed.expand_as(labels), Component.MISSING)
    rates = (impulse_rate, 0.) if impulse_mode == "rand" else (0., impulse_rate)
    return CorruptionTruth(labels, draw.signal + draw.shot_error + draw.read_error, draw.variance, rates)
