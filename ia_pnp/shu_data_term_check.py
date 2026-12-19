"""Matched four-call comparison of the whole-image Shu Eq. (7) data term."""
import json

import numpy as np
import torch
from PIL import Image

from journal_checks import ROOT, BlurOperator, configuration, load_frozen_drunet, motion_kernel_2d, simulate


@torch.inference_mode()
def solve(prior,op,y,obs,stretch,display_scale=1.):
    _,_,sigma,levels,_,pilot,_,_,_=configuration(y,obs,op,prior,not bool(obs.all()))
    x=z=pilot*display_scale
    v=op.forward(x)
    u=torch.zeros_like(v)
    q=torch.zeros_like(z)
    beta=max(.1,float(sigma)**-2)
    active=[]
    for level in levels[1:]:
        hx=op.forward(x)
        active.append(float((hx>1).float().mean()))
        target=y*(hx.clamp_min(1) if stretch else 1)
        t=hx+u-1/beta
        v=torch.where(obs,(t+(t.square()+4*target/beta).sqrt())/2,hx+u)
        z=display_scale*prior.denoise(((x+q)/display_scale).clamp(0,1),
                                     float(level)/display_scale).clamp(0,1)
        x=op.solve_quadratic(v-u,z-q,1).clamp_min(0)
        u=u+op.forward(x)-v
        q=q+x-z
    return z/display_scale,active


def main():
    torch.set_num_threads(4)
    device=torch.device("cuda" if torch.cuda.is_available() else "cpu")
    prior=load_frozen_drunet(device)
    frozen=json.loads((ROOT/"phase4_final/expanded_freeze.json").read_text())
    visited={r["file"].split("/")[-1] for r in frozen["images"]["CBSD68"]}
    files=[p for p in sorted((ROOT/"data/CBSD68/CBSD68/0").glob("*.png"))
           if p.name not in visited][-16:]
    rows=[]
    overexposed=[]
    for i,p in enumerate(files):
        clean=torch.as_tensor(np.array(Image.open(p).convert("RGB")),device=device)
        clean=clean.permute(2,0,1)[None].float()/255
        h,w=clean.shape[-2:]
        clean=clean[...,h//2-48:h//2+48,w//2-48:w//2+48]
        op=BlurOperator(motion_kernel_2d(13,-27),96,96,device)
        y,obs,_=simulate(clean,op,14921+i,8,12,.10,"dual",.10)
        for flag in (False,True):
            out,active=solve(prior,op,y,obs,flag)
            mse=float((out-clean).square().mean())
            rows.append(dict(scene=p.name,method="shu_eq7_stretch" if flag else "poisson_admm",
                             mse=mse,psnr=-10*np.log10(mse),stretch_trigger_fraction=active))
        gain=1.8
        signal=(gain*op.forward(clean)).clamp_min(0)
        rng=torch.Generator(device=device).manual_seed(78141+i)
        bright=torch.poisson(40*signal,generator=rng)/40
        bright=(bright+torch.randn(bright.shape,device=device,generator=rng)*.01).clamp(0,1)
        for flag in (False,True):
            out,active=solve(prior,op,bright,torch.ones_like(bright,dtype=torch.bool),flag,gain)
            mse=float((out-clean).square().mean())
            overexposed.append(dict(scene=p.name,method="shu_eq7_stretch" if flag else "poisson_admm",
                                    mse=mse,psnr=-10*np.log10(mse),stretch_trigger_fraction=active,
                                    detector_high_clip_fraction=float((bright==1).float().mean())))
        print(p.name,flush=True)
    (ROOT/"ia_pnp/journal_shu_component_results.json").write_text(json.dumps(
        dict(rows=rows,overexposed=overexposed,device=str(device),
             method_scope="Eq. 7 data term without SAM or Eq. 8"),
        indent=2,allow_nan=False)+"\n")


if __name__=="__main__":
    main()
