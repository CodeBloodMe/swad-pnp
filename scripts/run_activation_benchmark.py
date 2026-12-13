"""Development, configuration freeze, reserved-image validation, and blur transfer."""
import argparse
import csv
import hashlib
import io
import json
from pathlib import Path
from time import perf_counter
from zipfile import ZipFile

import numpy as np
from PIL import Image
import torch

from swad_pnp.degradations import BlurOperator, IdentityOperator, motion_kernel_2d
from swad_pnp.drunet import load_frozen_drunet
from swad_pnp.estimator import detect_impulse_outliers, estimate_poisson_gaussian_noise, pearson_kurtosis
from swad_pnp.metrics import compute_psnr, compute_ssim
from swad_pnp.simulation import simulate_corruption
from swad_pnp.splitting import solve_weighted_split

DEVELOPMENT = (1, 2, 4, 5, 7, 8, 10, 12)
RESERVED = (14, 15, 16, 17, 18)
# Parent photographs in reading order in Zhang et al., Figures 4 and 5.
PARENT_GROUPS = ((1, 2), (3, 4), (5, 6), (7, 8), (9, 10, 11, 12, 13), (14, 15), (16, 17), (18,))
PARENT = {crop: parent for parent, group in enumerate(PARENT_GROUPS, 1) for crop in group}
SEEDS = (17, 43, 71)
DENOISING = (
    ("gaussian15", 15, None, 0, "sp", 0),
    ("gaussian25", 25, None, 0, "sp", 0),
    ("shot_read", 15, 30, 0, "sp", 0),
    ("sp01", 15, 30, 0.01, "sp", 0),
    ("sp10", 15, 30, 0.10, "sp", 0),
    ("rand10", 15, 30, 0.10, "rand", 0),
)
TRANSFER = (
    ("motion_gaussian", 20, None, 0, "sp", 0),
    ("motion_sp05", 10, 40, 0.05, "sp", 0),
    ("masked_motion_sp05", 10, 40, 0.05, "sp", 0.2),
)
CANDIDATES = [
    {"family": "never", "threshold": 0.0},
    *({"family": "road", "threshold": t} for t in (0.006, 0.012, 0.020, 0.030, 0.050)),
    *({"family": "standardized_kurtosis", "threshold": t} for t in (3.8, 4.2, 5.0, 6.0)),
    *({"family": "standardized_tail", "threshold": t} for t in (0.002, 0.005, 0.010, 0.020, 0.030)),
]


def get_image(archive, scene, device):
    data = archive.read(f"McM/{scene}.tif", pwd=b"McM_CDM")
    with Image.open(io.BytesIO(data)) as image:
        pixels = np.array(image.convert("RGB"))
    top, left = [(length - 256) // 2 for length in pixels.shape[:2]]
    cropped = pixels[top:top+256, left:left+256]
    return torch.from_numpy(cropped).permute(2, 0, 1)[None].to(device=device, dtype=torch.float32) / 255


def synchronize(device):
    if device.type == "cuda":
        torch.cuda.synchronize(device)


def step(operator, y, weights, z, rho, solver):
    if isinstance(operator, IdentityOperator):
        return (weights * y + rho * z) / (weights + rho), 0, 0
    if solver == "uniform":
        return operator.solve_uniform_prox(y, z, rho), 0, 0
    if solver == "pcg":
        return operator.solve_weighted_prox(y, weights, z, rho, z, cg_iters=3, clip=False), 0, 0
    result = solve_weighted_split(operator, y, weights, z, rho, max(4 * rho, 1.5), z, max_iters=3)
    return result.image, result.iterations, int(not result.converged)


def gate_features(y, prediction, mask, support, road_fraction, shot_map):
    residual = y - prediction
    raw_kurt = pearson_kurtosis(residual, mask)
    # Center and scale each color channel using only candidate inliers.
    scaled = residual / shot_map.clamp(min=0.02)
    standardized = []
    for ch in range(y.shape[1]):
        values = scaled[:, ch][mask[:, ch]]
        inliers = scaled[:, ch][support[:, ch]]
        if inliers.numel() < 64:
            inliers = values
        if inliers.numel() < 64:
            continue
        median = inliers.median()
        mad = (1.4826 * (inliers - median).abs().median()).clamp(min=0.25)
        standardized.append((values - median) / mad)
    if not standardized:
        return dict(road=road_fraction, raw_kurtosis=raw_kurt, standardized_kurtosis=None, standardized_tail=None)
    values = torch.cat(standardized)
    return dict(road=road_fraction, raw_kurtosis=raw_kurt, standardized_kurtosis=pearson_kurtosis(values),
                standardized_tail=float((values.abs() > 4).float().mean()))


def activates(rule, features, blur):
    family = rule["family"]
    if family == "never":
        return False
    if family == "legacy":
        return (features["road"] > (0.012 if blur else 0.006)
                or (features["raw_kurtosis"] or 0) > (4.2 if blur else 3.8))
    return (features[family] or 0) > rule["threshold"]


def evaluate(prior, image, operator, corruption, missing):
    dev = image.device
    y = corruption.observation
    obs = corruption.observed.expand_as(y)
    blur = isinstance(operator, BlurOperator)
    obs_weights = obs.to(y.dtype)
    sync_start = perf_counter()
    _, _, sigma, _ = estimate_poisson_gaussian_noise(y, obs)
    sigma = max(sigma, 2 / 255)
    schedule = np.geomspace(max(49 / 255, sigma*1.8), max((7.65 if blur else 3) / 255, sigma*(0.85 if blur else 0.9)), 4)
    solver = "pcg" if missing else "uniform"
    rho = 0.23 * (sigma / schedule[0])**2
    first, _, _ = step(operator, y, obs_weights, y, rho, solver)
    pilot = prior.denoise(first.clamp(-0.2, 1.2), float(schedule[0])).clamp(0, 1)
    synchronize(dev)
    shared_ms = (perf_counter() - sync_start) * 1000

    gate_start = perf_counter()
    road_mask, repair, road_fraction = detect_impulse_outliers(y, k_mad=4.6, min_road_thresh=0.14, observed=obs)
    synchronize(dev)
    road_ms = (perf_counter() - gate_start) * 1000
    _, _, _, shot_map = estimate_poisson_gaussian_noise(y, road_mask)
    features = gate_features(y, operator.forward(pilot), obs, road_mask > 0.5, road_fraction, shot_map)
    synchronize(dev)
    gate_ms = (perf_counter() - gate_start) * 1000

    # The scene texture mask uses the reference only for scoring detector errors.
    gray = corruption.signal.mean(dim=1, keepdim=True)
    grad = (gray - gray.roll(1, -1)).abs() + (gray - gray.roll(1, -2)).abs()
    texture = grad > torch.quantile(grad.flatten(), 0.75)
    flagged = obs & (road_mask <= 0.5)
    for label, region in (("texture", texture), ("smooth", ~texture)):
        for typ, event in (("tp", obs & flagged & corruption.impulse),
                           ("fp", obs & flagged & ~corruption.impulse),
                           ("tn", obs & ~flagged & ~corruption.impulse),
                           ("fn", obs & ~flagged & corruption.impulse)):
            features[f"{label}_{typ}"] = int((event & region).sum())

    branches = [("hqs", y, obs_weights, solver)]
    if blur:
        branches.extend([("road_pcg", y, road_mask, "pcg"), ("road_admm", y, road_mask, "admm")])
    else:
        branches.append(("road_hqs", repair, obs_weights, "uniform"))

    outputs = {}
    for name, target, weights, approach in branches:
        synchronize(dev)
        start = perf_counter()
        z = pilot
        iterations = cap_hits = 0
        for sigma_d in schedule[1:]:
            x, steps, hits = step(operator, target, weights, z, 0.23 * (sigma / sigma_d)**2, approach)
            z = prior.denoise(x.clamp(-0.2, 1.2), float(sigma_d)).clamp(0, 1)
            iterations += steps
            cap_hits += hits
        synchronize(dev)
        branch_ms = (perf_counter()-start) * 1000
        outputs[name] = dict(psnr=compute_psnr(z, image), ssim=compute_ssim(z, image), branch_ms=branch_ms,
                             split_iterations=iterations, split_cap_hits=cap_hits)
    return features, outputs, shared_ms, road_ms, gate_ms


def collect(archive, prior, device, scenes, tasks, output_path, blur=False):
    operator = BlurOperator(motion_kernel_2d(19, 35), 256, 256, device) if blur else IdentityOperator()
    records = []
    writer = None
    with output_path.open("x", newline="", encoding="utf-8") as f:
        for scene in scenes:
            image = get_image(archive, scene, device)
            for task, gaussian, peak, rate, mode, missing in tasks:
                for seed in SEEDS:
                    c = simulate_corruption(image, operator, seed=scene * 1000 + seed, gaussian_sigma=gaussian/255,
                                            poisson_peak=peak, impulse_rate=rate, impulse_mode=mode,
                                            missing_rate=missing)
                    features, outputs, shared, road, gate = evaluate(prior, image, operator, c, missing)
                    digest = hashlib.sha256(c.observation.cpu().contiguous().numpy().tobytes()
                                            + c.observed.cpu().numpy().tobytes()).hexdigest()
                    base = dict(image_id=scene, parent_scene=PARENT[scene], task=task, seed=seed,
                                input_sha256=digest, impulse_present=bool(rate),
                                prior_calls=4, shared_ms=shared, road_ms=road, gate_ms=gate, **features)
                    records.append((base, outputs))
                    for branch, scores in outputs.items():
                        row = dict(base, branch=branch, **scores)
                        if writer is None:
                            writer = csv.DictWriter(f, fieldnames=list(row))
                            writer.writeheader()
                        writer.writerow(row)
                f.flush()
            print(f"{output_path.stem}: completed McMaster image {scene}", flush=True)
    return records


def choose_rule(records):
    """Maximize mean mixed PSNR gain with <=0.10 dB loss in each no-impulse task."""
    results = []
    for rule in CANDIDATES:
        parents = sorted({PARENT[scene] for scene in DEVELOPMENT})
        deltas = {task[0]: {parent: [] for parent in parents} for task in DENOISING}
        activations = {task[0]: {parent: [] for parent in parents} for task in DENOISING}
        for base, outputs in records:
            task = base["task"]
            fired = activates(rule, base, blur=False)
            method = "road_hqs" if fired else "hqs"
            deltas[task][base["parent_scene"]].append(outputs[method]["psnr"] - outputs["hqs"]["psnr"])
            activations[task][base["parent_scene"]].append(fired)
        means = {key: float(np.mean([np.mean(vals) for vals in groups.values()])) for key, groups in deltas.items()}
        worst_clean = min(means[t[0]] for t in DENOISING if not t[3])
        mean_mixed = float(np.mean([means[t[0]] for t in DENOISING if t[3]]))
        results.append(dict(rule=rule, feasible=worst_clean >= -0.10, mixed_gain=mean_mixed,
                            min_no_impulse_delta=worst_clean, deltas=means,
                            activation={k: float(np.mean([np.mean(v) for v in groups.values()]))
                                        for k, groups in activations.items()}))
    selected = max((r for r in results if r["feasible"]),
                   key=lambda r: (r["mixed_gain"], r["min_no_impulse_delta"]))
    return selected, results


def write_policies(path, records, rule, blur=False):
    with path.open("x", newline="", encoding="utf-8") as f:
        writer = None
        for base, outputs in records:
            robust = "road_pcg" if blur else "road_hqs"
            alt = "road_admm" if blur else robust
            fired = activates(rule, base, blur)
            legacy = activates({"family": "legacy"}, base, blur)
            policies = {
                "hqs": ("hqs", 0.0),
                "always_road": (robust, base["road_ms"]),
                "blind": (robust if fired else "hqs", base["gate_ms"]),
                "legacy_gate": (robust if legacy else "hqs", base["gate_ms"]),
                "type_oracle": (robust if base["impulse_present"] else "hqs",
                                base["road_ms"] if base["impulse_present"] else 0.0),
            }
            if blur:
                policies["always_road_admm"] = (alt, base["road_ms"])
                policies["blind_admm"] = (alt if fired else "hqs", base["gate_ms"])
            for policy, (branch, overhead) in policies.items():
                result = outputs[branch]
                row = dict(base, policy=policy, branch=branch, activated=branch != "hqs",
                           measured_path_ms=base["shared_ms"] + overhead + result["branch_ms"], **result)
                if writer is None:
                    writer = csv.DictWriter(f, fieldnames=list(row))
                    writer.writeheader()
                writer.writerow(row)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--archive", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    if {PARENT[i] for i in DEVELOPMENT} & {PARENT[i] for i in RESERVED}:
        raise ValueError("Development and reserved crops must come from disjoint parent photographs.")
    args.out.mkdir(parents=True, exist_ok=False)
    torch.set_num_threads(1)
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    prior = load_frozen_drunet(device)
    with ZipFile(args.archive) as archive, torch.no_grad():
        development = collect(archive, prior, device, DEVELOPMENT, DENOISING, args.out / "development_branches.csv")
        selected, trials = choose_rule(development)
        frozen = {
            "selected": selected, "candidates": trials, "development": DEVELOPMENT, "reserved": RESERVED,
            "parent_groups": PARENT_GROUPS,
            "seeds": SEEDS, "no_impulse_margin_db": 0.10, "denoising_tasks": DENOISING, "transfer_tasks": TRANSFER,
            "torch": str(torch.__version__), "device": (torch.cuda.get_device_name(device) if device.type == "cuda" else "CPU"),
            "script_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
            "archive_sha256": hashlib.sha256(args.archive.read_bytes()).hexdigest(),
        }
        with (args.out / "frozen_rule.json").open("x", encoding="utf-8") as f:
            json.dump(frozen, f, indent=2)
        print(f"Frozen activation rule: {selected['rule']}", flush=True)
        rule = selected["rule"]
        validation = collect(archive, prior, device, RESERVED, DENOISING, args.out / "validation_branches.csv")
        write_policies(args.out / "validation_policies.csv", validation, rule)
        transfer = collect(archive, prior, device, RESERVED, TRANSFER, args.out / "transfer_branches.csv", blur=True)
        write_policies(args.out / "transfer_policies.csv", transfer, rule, blur=True)


if __name__ == "__main__":
    main()
