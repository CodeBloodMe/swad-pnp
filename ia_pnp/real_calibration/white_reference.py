"""Identifiability for radiance relative to a measured 550 nm white standard."""
import json
import numpy as np

from bounds import DATA, ROOT, EXPOSURE, SIGNALS, Model, load_calibrations, radii, read_rows


def fit_slope(rows):
    t=np.array([float(r["exposure"]) for r in rows])
    y=np.array([float(r["mean"]) for r in rows])
    # Authors' 1/y^2 weighted least squares, with intercept.
    slope,intercept=np.linalg.lstsq(np.column_stack((t,np.ones(len(t))))/y[:,None],
                                    np.ones(len(t)),rcond=None)[0]
    return dict(slope=slope, intercept=intercept,points=len(t))


def main():
    states,_=load_calibrations()
    ref, = [r for r in read_rows(DATA/"FGS99L10_derived_properties.csv")
            if r["camera"].startswith("Camera 3:")]
    ptr=read_rows(DATA/"FGS99L10_3_550_ptc.csv")
    rows=sorted([r for r in ptr if .05*float(ref["full_well_dn"])<=float(r["mean"])
                 <=.95*float(ref["full_well_dn"])],key=lambda r:float(r["exposure"]))
    fits=[fit_slope(group) for group in (rows,rows[::2],rows[1::2])]
    reported=float(ref["response"])
    nominal=float(ref["k_adc"])*reported*EXPOSURE
    assert abs(fits[0]["slope"]/reported-1)<0.01
    records=[]
    split=[f["slope"] for f in fits[1:]]
    for label,slopes in (("reported_fixed",[reported]),("split_fit_sensitivity",split),
                         ("reported_and_refits",[reported,*split])):
        family=[dict(s,signal_scale=s["gain"]*b*EXPOSURE/nominal,white_flux_dn_s=b)
                for s in states for b in slopes]
        model=Model(family)
        for x in SIGNALS:
            k,u=[radii(model,x,12,64,v,tolerance=.003) for v in (False,True)]
            extra=[max(0.,u["lower"]-k["upper"]),u["upper"]-k["lower"]]
            records.append(dict(reference=label, nominal_e=x, relative_radiance=x/nominal,
                                known_relative=[k["lower"]/nominal,k["upper"]/nominal],
                                unknown_relative=[u["lower"]/nominal,u["upper"]/nominal],
                                extra_relative=[v/nominal for v in extra],
                                extra_percent_of_target=[100*v/x for v in extra],
                                known_witness=k,unknown_witness=u,states=family))
        model.native.cache_clear()
    (ROOT/"white_reference.json").write_text(json.dumps(dict(n=64,bits=12,
            white_run="FGS99L10",published_dn_per_s=reported,nominal_e=nominal,
            fits_all_even_odd=fits,records=records),indent=2,allow_nan=False)+"\n",encoding="utf-8")


if __name__=="__main__":
    main()
