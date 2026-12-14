"""Relative-radiance transfer test on real SCT5/SCT99 captures."""
import hashlib
import json
import sys

import numpy as np

from repeatability import ARCHIVE, HERE, IDS, SET, grab

sys.path.insert(0,str(HERE.parent))
from bounds import read_rows


def frames(kind, xy):
    label="3_550"
    x,y=xy
    signals=[]
    darks=[]
    exposures=set()
    for i in IDS:
        light,description=grab(SET/f"raw_data/{kind}/{label}/{label}_{i}_img.tif",y,x)
        dark,_=grab(SET/f"raw_data/{kind}_dark/{label}/{label}_{i}_drk.tif",y,x)
        exposure,=[float(s.split("=")[1]) for s in description.splitlines()
                   if s.startswith("exposure=")]
        exposures.add(exposure)
        signals.append(light)
        darks.append(dark)
    assert len(exposures)==1
    exposure=exposures.pop()
    # Grant both arms the same independent two-frame dark offset estimate.
    return (np.asarray(signals)-np.asarray(darks)[[0,2]].mean(axis=0))/exposure, exposure


def main():
    label="3_550"
    members=json.loads((ARCHIVE/"source_manifest.json").read_text())
    selected=[m for m in members if label in m["member"]]
    for entry in selected:
        with (ARCHIVE/entry["local"]).open("rb") as stream:
            assert hashlib.file_digest(stream,"sha256").hexdigest()==entry["sha256"]
    roi,=list((SET/"processed_data/SCT99/rois").rglob(f"{label}_*raw_data.csv"))
    csv=read_rows(roi)
    xy=[np.array([int(row[axis]) for row in csv]) for axis in ("x","y")]
    white,white_exposure=frames("SCT99",xy)
    dark_panel,low_exposure=frames("SCT5",xy)
    ref_map=white[[0,2]].mean(axis=0)
    reference=ref_map.mean()
    flat=ref_map/reference
    assert (flat>0).all() and (dark_panel.mean(axis=1)>0).all()
    w=white/flat
    scene=dark_panel/flat
    # A measured relative target estimated using independent training images.
    target=scene[[0,2]].mean()/reference
    trials=3000
    rng=np.random.default_rng(811940)
    sample=np.array([rng.choice(len(flat),64,replace=False) for _ in range(trials)])
    refs=np.array([rng.choice(len(flat),16,replace=False) for _ in range(trials)])
    rows=[]
    for j in (1,3):
        for r in (0,2,8,16):
            scene_mean=scene[j,sample[:,:64-r]].mean(axis=1)
            for method in ("nominal","same_session_reference","whole_roi_oracle"):
                if method=="same_session_reference" and r==0:
                    continue
                if method=="same_session_reference":
                    denominator=w[j,refs[:,:r]].mean(axis=1)
                elif method=="whole_roi_oracle":
                    denominator=w[j].mean()
                else:
                    denominator=reference
                error=scene_mean/denominator-target
                rows.append(dict(frame=IDS[j],r=r,method=method,relative_mse=float(np.mean(error**2)),
                                 bias=float(error.mean())))
    result=dict(target=target,white_exposure=white_exposure,low_exposure=low_exposure,seed=811940,
                placements=trials,training_frames=[0,16],test_frames=[8,24],
                source=selected,rows=rows)
    (HERE/"real_relative_results.json").write_text(json.dumps(result,indent=2)+"\n")
    for r in (0,2,8,16):
        for method in ("nominal","same_session_reference","whole_roi_oracle"):
            pair=[row["relative_mse"] for row in rows if row["method"]==method and row["r"]==r]
            if pair:
                print(r,method,np.mean(pair))


if __name__ == "__main__":
    main()
