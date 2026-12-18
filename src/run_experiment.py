"""Full experiment.

1) every setting in models.GRIDS is fitted on 'fit' and judged on 'val' (PR-AUC) -> report/trials.csv
2) the chosen setting of each model is refitted on the whole train period and scores the test period
3) ensemble C = mean rank of the four detectors
Outputs: report/trials.csv, report/chosen_settings.json, report/scores_test.parquet, report/scores_val.parquet,
         models/*.joblib
"""
import json, time
import joblib
import numpy as np
import pandas as pd
from sklearn.metrics import average_precision_score
from config import PROC, REP, MOD, KS
import models as M
from evaluate import prec_at_k


def main():
    df = pd.read_parquet(PROC)
    fit, val = df[df["sub"] == "fit"], df[df["sub"] == "val"]
    train, test = df[df.period == "train"], df[df.period == "test"]
    yv = val.Class.values
    print(f"fit {len(fit):,} ({fit.Class.sum()} frauds), val {len(val):,} ({yv.sum()}), "
          f"train {len(train):,}, test {len(test):,} ({test.Class.sum()})", flush=True)

    trials, chosen, val_scores = [], {}, {}
    # baselines without settings
    for cls in (M.RandomAlerts, M.ZScoreRule, M.AmountRule):
        m = cls().fit(fit); s = m.score(val)
        trials.append(dict(group="A", model=m.name, params="{}", val_pr_auc=average_precision_score(yv, s),
                           val_p50=prec_at_k(yv, s, 50), seconds=0.0))
        val_scores[m.name] = s
    # searched models
    for name, (cls, grid) in M.GRIDS.items():
        best = None
        for p in grid:
            t0 = time.time()
            m = cls(**p).fit(fit); s = m.score(val)
            ap = average_precision_score(yv, s)
            trials.append(dict(group="A" if name.startswith("Logistic") else "B", model=name, params=json.dumps(p),
                               val_pr_auc=ap, val_p50=prec_at_k(yv, s, 50), seconds=round(time.time() - t0, 1)))
            print(f"  {name:18s} {p}  val PR-AUC {ap:.4f}  ({time.time() - t0:.0f}s)", flush=True)
            if best is None or ap > best[0]:
                best = (ap, p, s)
        chosen[name] = best[1]; val_scores[name] = best[2]
    c_val = M.rank_ensemble([val_scores[d] for d in M.DETECTORS])
    trials.append(dict(group="C", model="Ensemble C (mean rank)", params=json.dumps({"members": M.DETECTORS}),
                       val_pr_auc=average_precision_score(yv, c_val), val_p50=prec_at_k(yv, c_val, 50), seconds=0.0))
    val_scores["Ensemble C"] = c_val
    pd.DataFrame(trials).to_csv(REP / "trials.csv", index=False)
    (REP / "chosen_settings.json").write_text(json.dumps(chosen, indent=1))
    print("chosen:", chosen, flush=True)

    # refit chosen settings on the whole train period, score test
    out = test[["Time", "hour_abs", "hour", "Amount", "Class"]].copy()
    fitted = {}
    for cls in (M.RandomAlerts, M.ZScoreRule, M.AmountRule):
        m = cls().fit(train); out[m.name] = m.score(test); fitted[m.name] = m
    for name, (cls, _) in M.GRIDS.items():
        t0 = time.time()
        m = cls(**chosen[name]).fit(train); out[name] = m.score(test); fitted[name] = m
        print(f"  refit {name} ({time.time() - t0:.0f}s)", flush=True)
    out["Ensemble C"] = M.rank_ensemble([out[d].values for d in M.DETECTORS])
    out.to_parquet(REP / "scores_test.parquet")
    v = val[["Time", "hour_abs", "Amount", "Class"]].copy()
    for k, s in val_scores.items():
        v[k] = s
    v.to_parquet(REP / "scores_val.parquet")
    for name, m in fitted.items():
        if isinstance(m, M.AE):
            joblib.dump({"sc": m.sc, "state": m.net.state_dict(), "params": m.p}, MOD / "autoencoder.joblib")
        else:
            joblib.dump(m, MOD / (name.split(" (")[0].replace(" ", "_").replace("-", "").lower() + ".joblib"))
    print("done", flush=True)


if __name__ == "__main__":
    main()
