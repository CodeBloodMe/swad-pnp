"""Check the priority of synthetic corruption events and latent targets."""
import torch

from swad_pnp.corruption_truth import Component, corruption_truth
from swad_pnp.degradations import IdentityOperator
from swad_pnp.simulation import simulate_corruption


if __name__ == "__main__":
    clean = torch.full((1, 3, 24, 28), .98)
    for mode, replacement in (("sp", Component.ENDPOINT_REPLACEMENT), ("rand", Component.UNIFORM_REPLACEMENT)):
        c = simulate_corruption(clean, IdentityOperator(), seed=431, gaussian_sigma=.17,
                                poisson_peak=20, impulse_rate=.4, impulse_mode=mode, missing_rate=.3)
        truth = corruption_truth(c, mode, .4)
        labels = truth.component
        observed = c.observed.expand_as(labels)
        assert (observed & c.impulse & c.clipped).any()
        assert (~observed & c.impulse & c.clipped).any()
        assert torch.equal(labels == Component.MISSING, ~observed)
        assert torch.equal(labels == replacement, observed & c.impulse)
        assert torch.equal(labels == Component.CLIPPED, observed & ~c.impulse & c.clipped)
        assert torch.equal(labels == Component.INLIER, observed & ~c.impulse & ~c.clipped)
        torch.testing.assert_close(truth.pre_clipping.clamp(0, 1)[observed & ~c.impulse],
                                   c.observation[observed & ~c.impulse])
        torch.testing.assert_close(truth.variance, clean / 20 + .17**2)
        assert truth.nominal_replacement_rates == ((.4, 0.) if mode == "rand" else (0., .4))
    print("Corruption label priority and latent quantities verified in both impulse modes.")
