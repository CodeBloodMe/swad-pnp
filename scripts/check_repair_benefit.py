"""Check masked-input invariance and reproduce two saved choices end to end."""
import csv
from zipfile import ZipFile

import torch
from run_activation_benchmark import DENOISING, get_image
from restore_repair_benefit import restore
from swad_pnp.degradations import IdentityOperator
from swad_pnp.drunet import load_frozen_drunet
from swad_pnp.metrics import compute_psnr
from swad_pnp.repair_benefit import probe_inputs
from swad_pnp.simulation import simulate_corruption


def main():
    torch.set_num_threads(1)
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    y = torch.zeros(1, 3, 64, 80)
    masked, witness = probe_inputs(y)
    changed = y.clone()
    changed[..., 2::4, 2::4] = 1
    second, second_witness = probe_inputs(changed)
    assert torch.equal(masked, second) and (witness != second_witness).all()
    print("Held-out RGB perturbation leaves both predictors' input unchanged.")
    prior = load_frozen_drunet(device)
    with open("phase3_activation/benefit_development.csv") as f:
        rows = list(csv.DictReader(f))
    with ZipFile("data/McMaster_official.zip") as archive:
        for branch in ("0", "1"):
            row = next(r for r in rows if r["activate"] == branch)
            scene = int(row["image"])
            clean = get_image(archive, scene, device)
            _, gaussian, peak, rate, mode, missing = next(t for t in DENOISING if t[0] == row["task"])
            c = simulate_corruption(clean, IdentityOperator(), seed=scene*1000+int(row["seed"]),
                                    gaussian_sigma=gaussian/255, poisson_peak=peak,
                                    impulse_rate=rate, impulse_mode=mode, missing_rate=missing)
            restored, decision = restore(c.observation, prior)
            score = compute_psnr(restored, clean)
            assert int(decision.repair) == int(branch) and abs(score - float(row["selected"])) < 1e-3
            print(f"Live restoration matches replay: scene={scene} task={row['task']} PSNR={score:.4f}")


if __name__ == "__main__":
    main()
