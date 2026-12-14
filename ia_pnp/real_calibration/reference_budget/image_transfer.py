"""Controlled image transfer check with the frozen SWaD-PnP continuation."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import sys
from time import perf_counter

import numpy as np
from PIL import Image
import torch


HERE = Path(__file__).resolve().parent
WORKSPACE = HERE.parents[2]
sys.path[:0] = [str(HERE.parent), str(WORKSPACE/"src")]

from bounds import EXPOSURE, load_calibrations
from swad_pnp.censored import responsibilities
from swad_pnp.censored_numerics import stable_components
from swad_pnp.drunet import load_frozen_drunet


SIZE = 64
SCALE = 12000
WHITE = 10000
PHOTOS = 6
LEVELS = (16/255, 9/255, 5/255)
PILOT_LEVEL = 23/255
RATES = (.015,.015)


def photos():
    frozen = json.loads((WORKSPACE/"phase4_final/expanded_freeze.json").read_text())
    used = {Path(r["file"]).name for r in frozen["images"]["Kodak"]}
    files = sorted((WORKSPACE/"data/Kodak24").glob("*.png"))
    chosen = [p for p in files if p.name not in used][:PHOTOS]
    assert len(chosen)==PHOTOS
    return chosen


def acquire(clean, state, rng, rates):
    bias,gain = state["bias"],state["gain"]
    dark = EXPOSURE*state["dark_rate"]
    read = np.sqrt(state["read_dn"]**2-1/12)
    noisy = rng.poisson(clean*SCALE+dark)/gain + bias + rng.normal(0,read,clean.shape)
    code = noisy.round().clip(0,4095)
    corruption = rng.random(clean.shape)
    uniform = corruption < rates[0]
    endpoints = (corruption>=rates[0]) & (corruption<sum(rates))
    code[uniform] = rng.integers(0, int(SCALE/gain+bias)+1, size=uniform.sum())
    code[endpoints] = 4095*rng.integers(0,2,size=endpoints.sum())
    return code


def masks(rng, allocations):
    tile_order = np.argsort(rng.random((SIZE//8,SIZE//8,64)),axis=2)
    return {r:(tile_order>=r).reshape(SIZE//8,SIZE//8,8,8).transpose(0,2,1,3)
            .reshape(SIZE,SIZE) for r in (0,*allocations)}


@torch.inference_mode()
def restore(prior, codes, observed, gain, bias, dark, read_dn, replacement_rates):
    device=next(prior.parameters()).device
    corrected=np.clip(((codes-bias)*gain-dark)/SCALE,0,1)
    corr = torch.tensor(corrected,device=device,dtype=torch.float32)[None,None].expand(-1,3,-1,-1)
    w = torch.tensor(observed,device=device,dtype=torch.float32)[None,None].expand_as(corr)
    values = corr*w
    numerator = torch.nn.functional.avg_pool2d(values,3,stride=1,padding=1)
    denominator = torch.nn.functional.avg_pool2d(w,3,stride=1,padding=1)
    initial = torch.where(w.bool(),corr,numerator / denominator.clamp_min(1/9))
    pilot = prior.denoise(initial,PILOT_LEVEL).clamp(0,1)
    variance = (pilot*SCALE + (gain*read_dn)**2)/SCALE**2
    std = variance.sqrt().clamp_min(1e-5)
    precision = w*((PILOT_LEVEL/std)**2)
    rhos = [.23*(PILOT_LEVEL/level)**2 for level in LEVELS]
    # Use the closed-form identity-operator update from scripts/final_methods.py.
    output = pilot
    rates = corr.new_tensor(replacement_rates)
    for level,rho in zip(LEVELS,rhos,strict=True):
        evidence,target,_ = stable_components(corr,output,std)
        weight = precision*responsibilities(corr,evidence,rates)[0]
        updated = (weight*target+rho*output)/(weight+rho)
        output = prior.denoise(updated.clamp(0,1),level).clamp(0,1)
    return output[0].mean(dim=0).cpu().numpy(), corrected


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--bias", type=float, nargs="*", default=[0,.002,.005],
                        help="Magnitude of paired positive/negative shared yield errors")
    parser.add_argument("--allocations", type=int, nargs="+", default=[8,16])
    parser.add_argument("--output", type=Path, default=HERE/"image_results.json")
    parser.add_argument("--clean-channel",action="store_true",help="Shot and read noise without replacements")
    args=parser.parse_args()
    if len(set(args.allocations))!=len(args.allocations) or not all(0<r<=16 for r in args.allocations):
        parser.error("use distinct allocations of 1 to 16 reference sites per tile")
    os.environ.setdefault("HF_HUB_OFFLINE","1")
    torch.set_num_threads(4)
    device=torch.device("cuda" if torch.cuda.is_available() else "cpu")
    prior=load_frozen_drunet(device)
    states,_=load_calibrations()
    gains=np.array([s["gain"] for s in states])
    bias=np.median([s["bias"] for s in states])
    dark=EXPOSURE*np.median([s["dark_rate"] for s in states])
    read=np.median([s["read_dn"] for s in states])
    rates=(0.,0.) if args.clean_channel else RATES
    results=[]
    for i,path in enumerate(photos()):
        image=np.asarray(Image.open(path).convert("L"),dtype=float)/255
        with path.open("rb") as stream:
            source_hash=hashlib.file_digest(stream,"sha256").hexdigest()
        # Use a prospectively selected central crop, without scoring-based recropping.
        row,col=(np.array(image.shape)-SIZE)//2
        scene=image[row:row+SIZE,col:col+SIZE]
        for j,state in enumerate((states[2],states[3])):
            rng=np.random.default_rng(741000+10*i+j)
            observed=masks(rng,args.allocations)
            raw=acquire(scene,state,rng,rates)
            reference_read=np.sqrt(state["read_dn"]**2-1/12)
            ref_noise=rng.normal(0,reference_read,SIZE*SIZE//4)
            # Reference errors are shared within an image and never given to inference.
            offsets=sorted({v for error in args.bias for v in (-error,error)})
            cases=[(r,"oracle",0,state["gain"],state["bias"],
                    EXPOSURE*state["dark_rate"],state["read_dn"]) for r in (0,*args.allocations)]
            cases += [(r,"nominal",0,float(np.median(gains)),bias,dark,read) for r in (0,*args.allocations)]
            for delta in offsets:
                k=rng.poisson(WHITE*(1+delta)+EXPOSURE*state["dark_rate"],len(ref_noise))
                ref=np.rint(k/state["gain"]+state["bias"]+ref_noise).clip(0,4095)
                for r in args.allocations:
                    count=SIZE*SIZE*r//64
                    den=np.clip(ref[:count].mean()-bias,WHITE/gains.max(),WHITE/gains.min())
                    cases.append((r,"reference",delta,float(WHITE/den),bias,dark,read))
            nominal_outputs={}
            for r,method,delta,g,b,d,rd in cases:
                start=perf_counter()
                restored, calibrated=restore(prior,raw,observed[r],g,b,d,rd,rates)
                error=(restored-scene)*SCALE
                results.append(dict(photo=path.name,
                    sha256=source_hash,
                    state=state["run"],method=method,r=r,reference_yield_error=delta,
                    gain=g,mse=float(np.mean(error**2)),bias=float(np.mean(error)),
                    observed_raw_mse=float(np.mean(((calibrated-scene)*SCALE)[observed[r]]**2)),
                    seconds=perf_counter()-start))
                if method=="nominal":
                    nominal_outputs[r]=(restored,g)
                if method=="reference":
                    baseline,nominal_gain=nominal_outputs[r]
                    rescaled=np.clip(((SCALE*baseline+d)*(g/nominal_gain)-d)/SCALE,0,1)
                    post_error=(rescaled-scene)*SCALE
                    results.append(dict(results[-1],method="posthoc",mse=float(np.mean(post_error**2)),
                                        bias=float(np.mean(post_error)),seconds=None))
        print(path.name,flush=True)
    metadata=dict(device=str(device),size=SIZE,photo_count=PHOTOS,rates=rates,
                  levels=LEVELS,pilot_sigma=PILOT_LEVEL,rows=results)
    args.output.write_text(json.dumps(metadata,indent=2,allow_nan=False)+"\n")


if __name__ == "__main__":
    main()
