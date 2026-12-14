"""Compute matched contrasts with resampling at the photo level."""
import json
from pathlib import Path

import numpy as np


ROOT = Path(__file__).resolve().parent


def summary(path):
    data=json.loads(path.read_text())
    keys={(r["photo"],r["state"]):None for r in data["rows"]}
    photos=sorted({p for p,_ in keys})
    rng=np.random.default_rng(31006)
    resamples=rng.integers(0,len(photos),size=(20000,len(photos)))
    lookup={(r["photo"],r["state"],r["r"],r["method"],r["reference_yield_error"]):r
            for r in data["rows"]}
    assert len(lookup)==len(data["rows"])
    out=[]
    groups=sorted({(r["method"],r["r"],r["reference_yield_error"]) for r in data["rows"]})
    for method,r,delta in groups:
        records=[lookup[p,s,r,method,delta] for p,s in keys]
        baseline_r0=np.array([lookup[p,s,0,"nominal",0]["mse"] for p,s in keys])
        baseline=np.array([lookup[p,s,r,"nominal",0]["mse"] for p,s in keys])
        truth=np.array([lookup[p,s,0,"oracle",0]["gain"] for p,s in keys])
        outcome=np.array([item["mse"] for item in records])
        bias=np.array([item["bias"] for item in records])
        paired=outcome-baseline
        blocks=np.array([np.mean([d for (p,_),d in zip(keys,paired,strict=True) if p==photo])
                         for photo in photos])
        interval=np.quantile(blocks[resamples].mean(axis=1),[.025,.975])
        entry=dict(method=method,r=r,shared_yield_error=delta,mean_mse=float(outcome.mean()),
                   mean_signed_bias_e=float(bias.mean()),
                   mean_abs_image_bias_e=float(abs(bias).mean()),
                   mae_gain_relative_percent=float(100*np.mean(np.abs(
                       np.array([item["gain"] for item in records])/truth-1))),
                   paired_delta_nominal_r0=float(np.mean(outcome-baseline_r0)),
                   paired_delta_nominal_matched=float(paired.mean()),
                   photo_bootstrap_matched_ci95=interval.tolist())
        out.append(entry)
    return dict(device=data["device"],photos=photos,noise_rates=data["rates"],groups=out)


def main():
    output={name:summary(ROOT/file) for name,file in (
        ("mixed","image_results.json"),("shot_read","image_read_shot_results.json"))}
    (ROOT/"image_summary.json").write_text(json.dumps(output,indent=2,allow_nan=False)+"\n")


if __name__ == "__main__":
    main()
