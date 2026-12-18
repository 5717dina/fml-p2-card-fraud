"""Python tools the agents may call. Every number shown in the app comes from here.

The tools read only the frozen ensemble's outputs (app/data/*). They never read true labels,
never retrain, and never change the number of alerts k.
"""
import json, os
from functools import lru_cache
from pathlib import Path
import pandas as pd

DATA = Path(os.getenv("P2_APP_DATA", Path(__file__).parent / "data"))
DETECTORS = ["LOF", "One-Class SVM", "Isolation Forest", "Autoencoder"]


@lru_cache(None)
def _scores():
    return pd.read_parquet(DATA / "test_alert_scores.parquet").set_index("tx_id")


@lru_cache(None)
def model_card():
    return json.loads((DATA / "model_card.json").read_text())


def hours():
    return sorted(_scores().hour_abs.unique().tolist())


def alert_queue(hour_from=None, hour_to=None):
    """The day's alert queue: the top-k transactions of the test period by the frozen ensemble score
    (k fixed in the model card). Optionally shows only the alerts inside an hour window."""
    s, k = _scores(), model_card()["k"]
    q = s.nsmallest(k, "rank_C")
    if hour_from is not None:
        q = q[(q.hour_abs >= hour_from) & (q.hour_abs <= hour_to)]
    return {"k": k, "n_transactions": int(len(s)), "n_in_window": int(len(q)),
            "alerts": [{"rank": int(r.rank_C), "tx_id": int(i), "hour": int(r.hour_abs), "clock_hour": int(r.clock_hour),
                        "amount_eur": round(float(r.amount), 2), "score": round(float(r.score_C), 4)}
                       for i, r in q.iterrows()]}


def detector_votes(tx_id: int):
    """Each detector's percentile for this transaction within the test period, and whether it reacts
    (top share given in the model card)."""
    r = _scores().loc[tx_id]; top = model_card()["react_top_share"]
    votes = {d: {"percentile": round(float(r[f"pct_{d}"]), 4), "reacts": bool(r[f"pct_{d}"] >= 1 - top)} for d in DETECTORS}
    return {"tx_id": int(tx_id), "rank": int(r.rank_C), "score": round(float(r.score_C), 4),
            "amount_eur": round(float(r.amount), 2), "hour": int(r.hour_abs), "clock_hour": int(r.clock_hour),
            "n_reacting": sum(v["reacts"] for v in votes.values()), "votes": votes}


def unusual_features(tx_id: int, n: int = 5):
    """The n features furthest from the training-period average (z-score; V1-V28 are anonymised PCA components)."""
    r = _scores().loc[tx_id]
    z = r[[c for c in r.index if c.startswith("z_")]].astype(float)
    top = z.abs().sort_values(ascending=False).head(n).index
    return {"tx_id": int(tx_id), "features": [{"feature": c[2:], "z": round(float(z[c]), 2)} for c in top],
            "n_features_abs_z_gt_3": int((z.abs() > 3).sum())}
