"""Render the measured white response and controlled image allocation results."""
import json
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np


ROOT = Path(__file__).resolve().parent


def main():
    measured = json.loads((ROOT/"measured_reference_results.json").read_text())
    images = json.loads((ROOT/"image_summary.json").read_text())["shot_read"]["groups"]
    figure, (left,right) = plt.subplots(1,2,figsize=(9.0,3.4),layout="constrained")
    for i,case in enumerate(measured["results"]):
        white = case["repeatability"]
        tile = white["patches"]["16"]
        values = [white["held_out_max_abs_relative"],tile["raw_contiguous_rmse"],
                  tile["two_frame_flat_contiguous_rmse"]]
        left.bar(np.arange(3)+(i-.5)*.33,100*np.array(values),width=.33,
                 color=("#155E75","#9A4F32")[i],
                 label=f"Camera {white['channel'][0]}")
    left.set_xticks(range(3),["400-pixel mean\nmax shift","16-pixel tile\nraw RMS","16-pixel tile\nflat-field RMS"])
    left.set(yscale="log",ylabel="Measured response error (%)",
             title="Held-out white frames")
    nominal = next(x["mean_mse"] for x in images if x["method"]=="nominal" and x["r"]==0)
    for method,label,color,marker in (("nominal","Nominal","#9A4F32","o"),
                                      ("reference","Gain in SWaD-PnP","#155E75","s"),
                                      ("posthoc","Gain after restoration","#525252","^")):
        rows = [x for x in images if x["method"]==method and x["shared_yield_error"]==0]
        right.plot([x["r"] for x in rows],[100*(x["mean_mse"]/nominal-1) for x in rows],
                   marker=marker,color=color,label=label,ls="--" if method=="posthoc" else "-")
    right.axhline(0,color="#9CA3AF",lw=1)
    right.set(xticks=[0,2,8,16],xlabel="Reference sites per 64 samples",
              ylabel="Mean MSE change vs. all-scene nominal (%)",
              title="Shot/read image control")
    for ax in (left,right):
        ax.legend(frameon=False,fontsize=8)
        ax.spines[["top","right"]].set_visible(False)
        ax.grid(axis="y",alpha=.2)
        ax.set_axisbelow(True)
    figure.savefig(ROOT/"reference_validation.pdf")
    figure.savefig(ROOT/"reference_validation.png",dpi=240)


if __name__ == "__main__":
    main()
