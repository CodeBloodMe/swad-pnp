"""Plot bounds for the absolute electron-exposure experiment."""
import json

import matplotlib.pyplot as plt
import numpy as np

from bounds import ROOT, load_calibrations
from risk_study import BUDGET, upper_risks


def main():
    result = json.loads((ROOT/"risk_study.json").read_text())
    states,_ = load_calibrations()
    lower, = [w["mse_lower"] for w in result["witnesses"] if w["n"]==64 and not w["known"]]
    figure, axes = plt.subplots(1,2,figsize=(8.4,3.4),layout="constrained")
    for known,color,label in ((False,"#A73F30","Unknown sensor"),(True,"#235987","Known sensor")):
        points = [w for w in result["witnesses"] if w["known"]==known]
        axes[0].plot([p["n"] for p in points],[p["mse_lower"] for p in points],
                     marker="o",color=color,label=label)
    axes[0].set(xscale="log",yscale="log",xlabel="Scene pixels",
                ylabel="Two-world MSE lower bound (electrons²)",title="Scene-only acquisition")
    axes[0].legend(frameon=False)
    tolerances = np.linspace(0,.008,81)
    axes[1].axhline(lower,color="#A73F30",ls="--",label="Scene-only risk lower bound")
    for r,color in ((8,"#705493"),(16,"#007D73"),(32,"#235987")):
        upper = [upper_risks(states,BUDGET,r,t)["mse_upper"] for t in tolerances]
        axes[1].plot(100*tolerances,upper,color=color,label=f"{r} references, upper bound")
    axes[1].set(xlabel="Allowed reference-yield error (%)",ylabel="Worst-case MSE bound (electrons²)",
                title="Equal budget of 64 pixels")
    axes[1].legend(frameon=False,fontsize=8)
    for ax in axes:
        ax.spines[["top","right"]].set_visible(False)
        ax.grid(alpha=.18)
    figure.savefig(ROOT/"risk_comparison.pdf")
    figure.savefig(ROOT/"risk_comparison.png",dpi=240)


if __name__ == "__main__":
    main()
