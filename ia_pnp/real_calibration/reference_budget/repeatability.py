"""Measure repeatability in held-out LOROS white frames and evaluate allocation."""
import hashlib
import json
from pathlib import Path
import sys

import numpy as np
from PIL import Image

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from bounds import DATA, read_rows
from risk_study import DirectSensor, search_lower, upper_risks


ARCHIVE = HERE/"archive"
SET = ARCHIVE/"dataset/E_dark_spectralon_validation"
IDS = (0,8,16,24)
N = 64


def grab(path, y, x):
    with Image.open(path) as im:
        recorded = np.array(im)
        descriptor = str(im.tag_v2.get(270,""))
    assert recorded.ndim==2 and recorded.max()<=4095
    return recorded[y,x].astype(float), descriptor


def white_repeatability(channel):
    label=f"{channel}_550"
    roi,=list((SET/"processed_data/SCT99/rois").rglob(f"{label}_*raw_data.csv"))
    samples = read_rows(roi)
    x,y = [np.array([int(p[axis]) for p in samples]) for axis in ("x","y")]
    white, dark = [],[]
    descriptors = {}
    for i in IDS:
        image, descriptors[str(i)] = grab(SET/f"raw_data/SCT99/{label}/{label}_{i}_img.tif",y,x)
        black, _ = grab(SET/f"raw_data/SCT99_dark/{label}/{label}_{i}_drk.tif",y,x)
        white.append(image)
        dark.append(black)
    corrected=np.array(white)-np.array(dark)
    means=corrected.mean(axis=1)
    training=means[[0,2]].mean()
    held=means[[1,3]]/training-1
    rng=np.random.default_rng(61904+channel)
    temporal_flat = corrected[[0,2]].mean(axis=0)/training
    assert np.all(temporal_flat>0)
    lookup={(a,b): k for k,(a,b) in enumerate(zip(x,y,strict=True))}
    patches={}
    for r in (8,16):
        draws=np.array([rng.choice(len(x),r,replace=False) for _ in range(4000)])
        local=corrected[:,draws].mean(axis=-1)
        errors=local/training-1
        width=r//4
        tiles=np.array([[lookup[(a+dx,b+dy)] for dx in range(width) for dy in range(4)]
                        for a in range(x.min(),x.max()-width+2)
                        for b in range(y.min(),y.max()-2)])
        held_pixels=corrected[[1,3]]
        raw_tiles=held_pixels[:,tiles].mean(axis=-1)/training-1
        flat_tiles=(held_pixels/temporal_flat)[:,tiles].mean(axis=-1)/training-1
        patches[str(r)]=dict(random_placement_quantiles=np.quantile(
            errors[[1,3]],[.025,.5,.975]).tolist(),
            random_placement_rmse=float(np.sqrt(np.mean(errors[[1,3]]**2))),
            contiguous_tile_count=len(tiles),
            raw_contiguous_rmse=float(np.sqrt(np.mean(raw_tiles**2))),
            two_frame_flat_contiguous_rmse=float(np.sqrt(np.mean(flat_tiles**2))),
            raw_contiguous_quantiles=np.quantile(raw_tiles,[.025,.5,.975]).tolist(),
            two_frame_flat_contiguous_quantiles=np.quantile(flat_tiles,[.025,.5,.975]).tolist())
    return dict(channel=label,frames=IDS,roi_xy=[int(x.min()),int(y.min()),int(x.max()),int(y.max())],
                n_roi=len(x), frame_mean_dn=means.tolist(), train_mean_dn=float(training),
                held_out_relative_errors=held.tolist(),
                held_out_max_abs_relative=float(max(abs(held))),
                roi_temporal_cv=float(means.std(ddof=1)/means.mean()),
                static_roi_spatial_cv=float(corrected.mean(axis=0).std(ddof=1)/means.mean()),
                max_native_roi=int(np.max(white)), patches=patches,
                tiff_description=descriptors)


def calibrations(channel, common_band):
    sets=[]
    for path in sorted(DATA.glob("*_derived_properties.csv")):
        row, = [r for r in read_rows(path) if r["camera"].startswith(f"Camera {channel}:")]
        if common_band and "550 nm" not in row["camera"]:
            continue
        sets.append(dict(run=path.name,gain=float(row["k_adc"]),bias=float(row["bias_dn"]),
                         read_dn=float(row["read_noise_dn"]),dark_rate=float(row["dark_current_e"])))
    assert len(sets)>=2
    return sets


def allocation(repeats,box):
    sensor=DirectSensor(box)
    scene=search_lower(sensor,8192,N,False)
    sensor.native.cache_clear()
    oracle=upper_risks(box,N,0,0)["oracle_mse_upper"]
    tolerance=repeats["held_out_max_abs_relative"]
    rows=[]
    for label,error in (("exact_reference",0.),("observed_within_session_proxy",tolerance),
                        ("shared_0.5_percent",.005)):
        for r in (8,16):
            ref=upper_risks(box,N,r,error)
            rows.append(dict(ref,condition=label,separates_from_scene_only=bool(ref["mse_upper"]<scene["mse_lower"]),
                             oracle_matched_scene_upper=upper_risks(box,N-r,0,0)["oracle_mse_upper"]))
    return dict(calibrations=box,scene_only_lower=scene,known_sensor_mse_upper=oracle,allocations=rows)


def main():
    source=json.loads((ARCHIVE/"source_manifest.json").read_text())
    for item in source:
        assert hashlib.sha256((ARCHIVE/item["local"]).read_bytes()).hexdigest()==item["sha256"]
    results=[]
    for camera in (3,6):
        repeats=white_repeatability(camera)
        results.append(dict(repeatability=repeats,budget=allocation(repeats,calibrations(camera,True))))
    results[1]["full_table_sensitivity"]=allocation(results[1]["repeatability"],calibrations(6,False))
    (HERE/"measured_reference_results.json").write_text(json.dumps(
        dict(source=source, results=results),indent=2,allow_nan=False)+"\n",encoding="utf-8")
    for case in results:
        print(case["repeatability"]["channel"],case["repeatability"]["held_out_relative_errors"],
              case["budget"]["scene_only_lower"]["mse_lower"])
        print([(row["condition"],row["r"],round(row["mse_upper"],2))
               for row in case["budget"]["allocations"]])


if __name__ == "__main__":
    main()
