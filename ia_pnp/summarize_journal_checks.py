"""Aggregate benchmark outcomes with scene-paired intervals."""
import json
from pathlib import Path

import numpy as np


ROOT = Path(__file__).resolve().parent


def summarize(rows, paired_reference):
    index = {}
    for row in rows:
        index.setdefault(row["method"], {})[row["scene"]] = row
    reference = index[paired_reference]
    metrics={}
    for method,cases in sorted(index.items()):
        assert len(cases)==len(reference) and cases.keys()==reference.keys()
        psnr = np.array([row["psnr"] for row in cases.values()])
        differences = np.array([row["psnr"]-reference[k]["psnr"] for k,row in cases.items()])
        rng = np.random.default_rng(33721)
        picks = rng.integers(0,len(cases),size=(20000,len(cases)))
        interval = np.quantile(differences[picks].mean(axis=1),[.025,.975])
        metrics[method]=dict(n=len(cases),mean_scene_psnr=float(psnr.mean()),
                             mean_mse=float(np.mean([row["mse"] for row in cases.values()])),
                             delta_psnr_vs_swad=float(differences.mean()),paired_ci95=interval.tolist(),
                             better=int(np.sum(differences>0)))
    return metrics


def main():
    outcomes={}
    for panel in ("motion","lol","raw"):
        path=ROOT/f"journal_{panel}_results.json"
        if not path.is_file():
            continue
        data=json.loads(path.read_text())
        rows=data["rows"]
        if panel=="motion":
            source=ROOT/"journal_shu_component_results.json"
            if source.is_file():
                shu=json.loads(source.read_text())
                rows += shu["rows"]
                if shu.get("overexposed"):
                    outcomes["overexposed_component"]=summarize(shu["overexposed"],"poisson_admm")
        outcomes[panel]=summarize(rows,"swad")
    (ROOT/"journal_check_summary.json").write_text(json.dumps(outcomes,indent=2,allow_nan=False)+"\n")
    for panel,result in outcomes.items():
        print(panel)
        for method,row in result.items():
            print(method,round(row["mean_scene_psnr"],3),
                  round(row["delta_psnr_vs_swad"],3),[round(x,3) for x in row["paired_ci95"]])


if __name__=="__main__":
    main()
