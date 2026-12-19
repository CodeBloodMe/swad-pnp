"""Held-out restoration checks with shared operators and a frozen denoiser."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import sys

os.environ.setdefault("HF_HUB_OFFLINE","1")
import numpy as np
from PIL import Image
from scipy.io import loadmat,whosmat
import torch
import torch.nn.functional as F

ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/"src"),str(ROOT/"scripts")]
from run_censored_benchmark import configuration
from run_final_evaluation import simulate
from swad_pnp.censored import fit_contamination,responsibilities
from swad_pnp.censored_numerics import stable_components
from swad_pnp.degradations import BlurOperator,IdentityOperator,motion_kernel_2d
from swad_pnp.drunet import load_frozen_drunet
from swad_pnp.metrics import compute_ssim


def variance_fit(y,pred,std,rates,obs):
    """Fit bounded shot/read variance to posterior-weighted interior residuals."""
    logp,*_=stable_components(y,pred,std)
    w=responsibilities(y,logp,rates)[0]*(obs & (y>0) & (y<1))
    mass=w.sum().clamp_min(1e-8)
    mean=(w*pred).sum()/mass
    res2=(y-pred).square()
    rmean=(w*res2).sum()/mass
    slope=((w*(pred-mean)*(res2-rmean)).sum()/
           (w*(pred-mean).square()).sum().clamp_min(1e-8)).clamp_min(0)
    return slope,(rmean-slope*mean).clamp_min(0)


@torch.inference_mode()
def evaluate(prior,op,y,truth,methods,scene,observed=None,raw=False,
             report_endpoint=False):
    observed=torch.ones_like(y,dtype=torch.bool) if observed is None else observed
    missing=not bool(observed.all())
    obs,w,sigma,levels,_,pilot,pred,shot,read=configuration(y,observed,op,prior,missing)
    lo,hi=(.55*sigma)**2,(1.8*sigma)**2
    initial_std=(shot*pred+read).clamp(lo,hi).sqrt()
    initial_rates=fit_contamination(y,pred,initial_std,obs)
    scores=[]
    for method in ("input",*methods):
        z=y if method=="input" else pilot
        std,rates=initial_std,initial_rates
        for level in (() if method=="input" else levels[1:]):
            pred=op.forward(z).clamp(0,1)
            if method in ("refresh_both","refresh_variance"):
                a,b=variance_fit(y,pred,std,rates,obs)
                std=((std.square()+(a*pred+b).clamp(lo,hi))*.5).sqrt()
            if method in ("refresh_both","refresh_rates"):
                rates=fit_contamination(y,pred,std,obs)
            rho=.23*(sigma/level)**2
            target,weight=y,w
            if method=="prior_only":
                # Same pilot and continuation, with subsequent data terms removed.
                weight=torch.zeros_like(w)
            elif method=="endpoint_mask":
                # Simple, parameter-free control: ignore recorded endpoints.
                weight=w*((y>0)&(y<1)).to(y.dtype)
            elif method=="upper_mask":
                # Isolate the published non-saturation-mask idea with a common backbone.
                # Fix threshold and a radius matched to the motion kernel support.
                core=((pred>=.98).all(1,keepdim=True)|(y>=.98).all(1,keepdim=True))
                weight=w*(1-F.max_pool2d(core.to(y.dtype),13,1,6))
            elif method!="hqs":
                logp,target,_=stable_components(y,pred,std)
                weight=w*(sigma/std).square()*responsibilities(y,logp,rates)[0]
                if method=="observed_target":
                    target=y
                elif method=="upper_target":
                    target=torch.where(y>=1,target,y)
                elif method=="lower_target":
                    target=torch.where(y<=0,target,y)
            if isinstance(op,IdentityOperator):
                fit=(weight*target+rho*z)/(weight+rho)
            else:
                fit=op.solve_weighted_prox(target,weight,z,rho,z,cg_iters=3,rtol=1e-7,clip=False)
            z=prior.denoise(fit.clamp(0,1),float(level)).clamp(0,1)
        pred=z.mean(1) if raw else z
        ref=truth.mean(1) if raw else truth
        mse=float((pred-ref).square().mean())
        row=dict(scene=scene,method=method,mse=mse,psnr=-10*np.log10(max(mse,1e-15)),
                 ssim=None if raw else compute_ssim(pred,ref))
        if report_endpoint:
            observed_value=y.mean(1) if raw else y
            for name,mask in (("upper",observed_value>=1),
                              ("lower",observed_value<=0),
                              ("interior",(observed_value>0)&(observed_value<1))):
                row[f"{name}_count"]=int(mask.sum())
                row[f"{name}_mse"]=float((pred[mask]-ref[mask]).square().mean()) if mask.any() else None
        scores.append(row)
    return scores


def tensor(path,device):
    pixels=np.array(Image.open(path).convert("RGB"))
    return torch.as_tensor(pixels,device=device).permute(2,0,1)[None].float()/255


def lol(prior,device):
    path=ROOT/"data/LOLv1/lol_dataset/eval15"
    methods=("hqs","swad","refresh_rates","refresh_variance","refresh_both")
    rows=[]
    for p in sorted((path/"low").glob("*.png")):
        y=tensor(p,device)
        ref=tensor(path/"high"/p.name,device)
        # One input-only exposure normalization, identical in every arm.
        gain=float((.7/y.quantile(.95).clamp_min(.01)).clamp(1,12))
        rows.extend(dict(row,gain=gain) for row in
                    evaluate(prior,IdentityOperator(),(gain*y).clamp(0,1),ref,methods,p.name))
        print(p.name,flush=True)
    assert len({r["scene"] for r in rows})==15
    return rows


def raw_patches(prior,device):
    dirname=ROOT/"data/SIDD-CC"
    def read(kind):
        path=dirname/f"Benchmark{kind}BlocksRaw.mat"
        if path.with_suffix(".mat.resume").is_file():
            path=path.with_suffix(".mat.resume")
        assert path.stat().st_size==243269824
        key,=[name for name,shape,_ in whosmat(path) if len(shape)==4 and shape[1:]==(32,256,256)]
        data=loadmat(path,variable_names=[key])[key]
        with path.open("rb") as stream:
            sha=hashlib.file_digest(stream,"sha256").hexdigest()
        return data[:,0].copy(),sha
    scenes,sha_y=read("Noisy")
    truth,sha_x=read("Gt")
    assert scenes.shape==truth.shape and scenes.ndim==3
    rows=[]
    def tensorize(tile):
        a=np.stack([tile[i::2,j::2] for i in (0,1) for j in (0,1)])
        return torch.as_tensor(a,device=device).float()[:,None].expand(-1,3,-1,-1)
    for i,(y,x) in enumerate(zip(scenes,truth,strict=True)):
        # Keep negative measurements for input clipping counts and score un-clipped target.
        out=evaluate(prior,IdentityOperator(),tensorize(y).clamp(0,1),tensorize(x),
                     ("hqs","swad","refresh_rates","refresh_variance","refresh_both"),str(i),raw=True)
        rows.extend(dict(r,input_below_zero=float((y<0).mean())) for r in out)
        print(i,flush=True)
    return dict(hashes=dict(noisy=sha_y,gt=sha_x),rows=rows)


def motion(prior,device):
    frozen=json.loads((ROOT/"phase4_final/expanded_freeze.json").read_text())
    old={Path(f["file"]).name for f in frozen["images"]["CBSD68"]}
    files=[p for p in sorted((ROOT/"data/CBSD68/CBSD68/0").glob("*.png")) if p.name not in old][-16:]
    assert len(files)==16
    methods=("hqs","upper_mask","swad","refresh_rates","refresh_variance","refresh_both")
    rows=[]
    for i,p in enumerate(files):
        clean=tensor(p,device)
        h,w=clean.shape[-2:]
        clean=clean[...,h//2-48:h//2+48,w//2-48:w//2+48]
        op=BlurOperator(motion_kernel_2d(13,-27),96,96,device)
        y,obs,_=simulate(clean,op,14921+i,8,12,.10,"dual",.10)
        rows.extend(evaluate(prior,op,y,clean,methods,p.name,obs))
        print(p.name,flush=True)
    return rows


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("panel",choices=("lol","motion","raw"))
    task=parser.parse_args().panel
    torch.set_num_threads(4)
    device=torch.device("cuda" if torch.cuda.is_available() else "cpu")
    prior=load_frozen_drunet(device)
    results={"lol":lol,"motion":motion,"raw":raw_patches}[task](prior,device)
    payload=results if isinstance(results,dict) else dict(rows=results)
    payload.update(panel=task,device=str(device))
    (ROOT/f"ia_pnp/journal_{task}_results.json").write_text(json.dumps(payload,indent=2,allow_nan=False)+"\n")


if __name__=="__main__":
    main()
