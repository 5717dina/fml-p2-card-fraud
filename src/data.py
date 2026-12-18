"""Load the ULB credit-card data, remove duplicates, build features and the time-ordered split.

Split (all by Time, never random):
  train = first 70% of rows; test = rows at least 1 hour after the last train row
  fit   = first 85% of train; val = train rows at least 1 hour after the last fit row
Final models are refit on the whole train period.
"""
import numpy as np
import pandas as pd
from config import RAW, PROC, REP, TRAIN_FRAC, VAL_FRAC, GAP_SEC, V_COLS


def load_raw(path=RAW):
    df = pd.read_csv(path)
    df["Class"] = df["Class"].astype(str).str.strip("'\"").astype(int)
    return df


def build(df):
    n_raw, f_raw = len(df), int(df.Class.sum())
    df = df.drop_duplicates().sort_values("Time", kind="stable").reset_index(drop=True)
    df["log_amount"] = np.log1p(df.Amount)
    df["hour"] = (df.Time // 3600 % 24).astype(int)
    df["hour_abs"] = (df.Time // 3600).astype(int)       # hour since start, used for blocks and plots

    n = len(df)
    n_train = int(round(TRAIN_FRAC * n))
    t_train_end = df.Time.iloc[n_train - 1]
    period = np.array(["gap"] * n, dtype=object)
    period[:n_train] = "train"
    period[(np.arange(n) >= n_train) & (df.Time.values >= t_train_end + GAP_SEC)] = "test"

    n_fit = int(round((1 - VAL_FRAC) * n_train))
    t_fit_end = df.Time.iloc[n_fit - 1]
    sub = np.array(["gap"] * n, dtype=object)
    sub[:n_fit] = "fit"
    sub[(np.arange(n) >= n_fit) & (np.arange(n) < n_train) & (df.Time.values >= t_fit_end + GAP_SEC)] = "val"
    sub[period == "test"] = "test"
    sub[(np.arange(n) >= n_train) & (period != "test")] = "gap"
    df["period"] = period
    df["sub"] = sub

    summ = {"rows_raw": n_raw, "frauds_raw": f_raw, "rows_dedup": n, "frauds_dedup": int(df.Class.sum()),
            "duplicates_removed": n_raw - n}
    for name, mask in [("fit", sub == "fit"), ("val", sub == "val"), ("train", period == "train"),
                       ("test", period == "test"), ("gap_val", (sub == "gap") & (period == "train")),
                       ("gap_test", period == "gap")]:
        g = df[mask]
        summ[f"{name}_rows"] = len(g)
        summ[f"{name}_frauds"] = int(g.Class.sum())
        if len(g):
            summ[f"{name}_t_start_h"] = round(g.Time.min() / 3600, 2)
            summ[f"{name}_t_end_h"] = round(g.Time.max() / 3600, 2)
    summ["test_hours"] = round((df.Time[period == "test"].max() - df.Time[period == "test"].min()) / 3600, 2)
    return df, summ


if __name__ == "__main__":
    df, summ = build(load_raw())
    df.to_parquet(PROC)
    lines = [f"{k}: {v}" for k, v in summ.items()]
    (REP / "data_summary.txt").write_text("\n".join(lines) + "\n")
    print("\n".join(lines))
    hourly = df.groupby("hour_abs").agg(n=("Class", "size"), frauds=("Class", "sum"),
                                        period=("period", lambda s: s.mode().iat[0]))
    hourly.to_csv(REP / "counts_by_hour.csv")
