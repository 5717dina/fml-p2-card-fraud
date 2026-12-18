"""Freeze the app model (ensemble C of the four detectors refit on the train period) and write app/data/.

The app gets scores and feature deviations only. True labels are not written to app/data/.
"""
import json
import numpy as np
import pandas as pd
from scipy.stats import rankdata
from config import PROC, REP, APP, Z_COLS, K_MAIN, REVIEW_COST
from models import DETECTORS

REACT_TOP = 0.01   # a detector "reacts" when the transaction is in its top 1% of the test period


def main():
    df = pd.read_parquet(PROC)
    train, test = df[df.period == "train"], df[df.period == "test"]
    s = pd.read_parquet(REP / "scores_test.parquet")
    assert (s.index == test.index).all()
    out = pd.DataFrame({"tx_id": test.index.values, "time_sec": test.Time.values, "hour_abs": test.hour_abs.values,
                        "clock_hour": test.hour.values, "amount": test.Amount.values,
                        "score_C": s["Ensemble C"].values})
    out["rank_C"] = rankdata(-out.score_C.values, method="ordinal").astype(int)
    for d in DETECTORS:
        out[f"pct_{d}"] = rankdata(s[d].values) / len(s)          # percentile within the test period
    mu, sd = train[Z_COLS].mean(), train[Z_COLS].std(ddof=0)
    z = ((test[Z_COLS] - mu) / sd).round(3)
    z.columns = [f"z_{c}" for c in Z_COLS]
    out = pd.concat([out.reset_index(drop=True), z.reset_index(drop=True)], axis=1)
    out.to_parquet(APP / "test_alert_scores.parquet")

    mt = pd.read_csv(REP / "main_table.csv").set_index("model")
    meta = json.loads((REP / "analysis_meta.json").read_text())
    card = {"model": "Ensemble C: mean rank of " + ", ".join(DETECTORS),
            "settings": json.loads((REP / "chosen_settings.json").read_text()),
            "k": K_MAIN, "react_top_share": REACT_TOP, "review_cost_eur": REVIEW_COST,
            "test_hours": meta["test_hours"], "test_start_hour": int(out.hour_abs.min()), "test_end_hour": int(out.hour_abs.max()),
            "n_test": int(len(out)),
            "test_pr_auc": round(float(mt.loc["Ensemble C", "pr_auc"]), 4),
            "test_p_at_100": round(float(mt.loc["Ensemble C", "p@100"]), 4)}
    (APP / "model_card.json").write_text(json.dumps(card, indent=1))
    print(json.dumps(card, indent=1))


if __name__ == "__main__":
    main()
