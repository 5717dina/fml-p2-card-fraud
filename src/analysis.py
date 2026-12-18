"""Main table, H1-H4 tests (hour-block bootstrap), alert value, figures."""
import json
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from sklearn.metrics import average_precision_score, precision_recall_curve
from config import REP, FIG, PROC, KS, K_MAIN, REVIEW_COST
from evaluate import metrics, bootstrap, ci, prec_at_k, jaccard_topk, top_idx, net_saving
from models import DETECTORS

ORDER = ["Random alerts", "z-score rule", "Amount rule", "Logistic (supervised)",
         "LOF", "One-Class SVM", "Isolation Forest", "Autoencoder", "Ensemble C"]
GROUP = {"Random alerts": "A", "z-score rule": "A", "Amount rule": "A", "Logistic (supervised)": "A (supervised)",
         **{d: "B" for d in DETECTORS}, "Ensemble C": "C"}
COL = {"A": "#9c9c9c", "A (supervised)": "#f47230", "B": "#257de0", "C": "#00b894"}
plt.rcParams.update({"font.size": 9, "axes.spines.top": False, "axes.spines.right": False,
                     "axes.edgecolor": "#666666", "axes.labelcolor": "#191919", "xtick.color": "#666666",
                     "ytick.color": "#666666", "axes.grid": True, "grid.color": "#e6e6e6", "grid.linewidth": 0.6})


def save(fig, name):
    fig.tight_layout(); fig.savefig(FIG / name, dpi=150); plt.close(fig)


def main():
    s = pd.read_parquet(REP / "scores_test.parquet")
    y, amt, hrs = s.Class.values, s.Amount.values, s.hour_abs.values
    test_hours = (s.Time.max() - s.Time.min()) / 3600
    k_day = int(round(K_MAIN * test_hours / 24))
    ks = tuple(sorted(set(KS) | {k_day}))
    sc = {m: s[m].values for m in ORDER}
    trials = pd.read_csv(REP / "trials.csv")
    best_b_val = (trials[trials.model.isin(DETECTORS)].sort_values("val_pr_auc", ascending=False).model.iat[0])

    # ---- bootstrap (whole clock hours resampled, same draws for every model) ----
    fns = {}
    for m in ORDER:
        fns[f"ap|{m}"] = (lambda m: lambda yb, sb: average_precision_score(yb, sb[m]))(m)
        fns[f"p100|{m}"] = (lambda m: lambda yb, sb: prec_at_k(yb, sb[m], K_MAIN))(m)
        fns[f"pday|{m}"] = (lambda m: lambda yb, sb: prec_at_k(yb, sb[m], k_day))(m)
    B = bootstrap(y, sc, hrs, fns)

    rows = []
    for m in ORDER:
        r = {"group": GROUP[m], "model": m, **metrics(y, sc[m], amt, ks)}
        r["pr_auc_lo"], r["pr_auc_hi"] = ci(B[f"ap|{m}"])
        r["p@100_lo"], r["p@100_hi"] = ci(B[f"p100|{m}"])
        r[f"p@{k_day}_lo"], r[f"p@{k_day}_hi"] = ci(B[f"pday|{m}"])
        rows.append(r)
    main_t = pd.DataFrame(rows)
    main_t.to_csv(REP / "main_table.csv", index=False, float_format="%.4f")

    # ---- hypotheses ----
    H = []
    def add(h, comp, a, b, stat="ap"):
        key = {"ap": "ap", "p100": "p100"}[stat]
        d = B[f"{key}|{a}"] - B[f"{key}|{b}"]
        point = (average_precision_score(y, sc[a]) - average_precision_score(y, sc[b])) if stat == "ap" \
            else prec_at_k(y, sc[a], K_MAIN) - prec_at_k(y, sc[b], K_MAIN)
        lo, hi = ci(d)
        H.append(dict(hypothesis=h, comparison=comp, metric="PR-AUC" if stat == "ap" else "precision@100",
                      diff=point, ci_lo=lo, ci_hi=hi, share_draws_gt0=float((d > 0).mean())))
    for m in DETECTORS + ["Ensemble C"]:
        add("H1", f"{m} - z-score rule", m, "z-score rule", "p100")
    add("H2", f"Ensemble C - best single B on validation ({best_b_val})", "Ensemble C", best_b_val)
    best_b_test = max(DETECTORS, key=lambda d: average_precision_score(y, sc[d]))
    if best_b_test != best_b_val:
        add("H2 (ref.)", f"Ensemble C - best single B on test ({best_b_test})", "Ensemble C", best_b_test)
    for m in DETECTORS + ["Ensemble C"]:
        add("H3", f"Logistic - {m}", "Logistic (supervised)", m)
    hyp = pd.DataFrame(H)
    hyp.to_csv(REP / "hypothesis_tests.csv", index=False, float_format="%.4f")

    # H4: overlap of the top-100 lists
    jac = pd.DataFrame(index=DETECTORS, columns=DETECTORS, dtype=float)
    for a in DETECTORS:
        for b in DETECTORS:
            jac.loc[a, b] = jaccard_topk(sc[a], sc[b], K_MAIN)
    jac.to_csv(REP / "top100_jaccard.csv", float_format="%.3f")
    caught = {d: set(top_idx(sc[d], K_MAIN)[y[top_idx(sc[d], K_MAIN)] == 1]) for d in DETECTORS}
    union = set().union(*caught.values())
    ov = {"pairs": {f"{a} | {b}": round(jac.loc[a, b], 3) for i, a in enumerate(DETECTORS) for b in DETECTORS[i + 1:]},
          "frauds_caught_top100": {d: len(c) for d, c in caught.items()},
          "frauds_caught_union_of_4": len(union),
          "frauds_caught_ensemble_top100": int(y[top_idx(sc["Ensemble C"], K_MAIN)].sum()),
          "test_frauds": int(y.sum())}
    (REP / "top100_overlap.json").write_text(json.dumps(ov, indent=1))

    # ---- alert value: net saving by k ----
    kgrid = np.unique(np.r_[np.arange(10, 501, 10), k_day])
    sav = pd.DataFrame({m: [net_saving(y, sc[m], amt, k) for k in kgrid] for m in ORDER}, index=kgrid)
    sav.index.name = "k"; sav.to_csv(REP / "net_saving_by_k.csv", float_format="%.1f")

    # ---- validation vs test (optimism check) ----
    v = pd.read_parquet(REP / "scores_val.parquet")
    vt = pd.DataFrame({"val_pr_auc": [average_precision_score(v.Class, v[m]) if m in v else np.nan for m in ORDER],
                       "test_pr_auc": [average_precision_score(y, sc[m]) for m in ORDER]}, index=ORDER)
    vt.to_csv(REP / "val_vs_test.csv", float_format="%.4f")

    # ---- capacity: recall and precision when more alerts could be reviewed ----
    kk = [50, 100, 200, 500, 1000, 2000, 5000]
    from evaluate import rec_at_k
    cap = pd.DataFrame([{"model": m, "k": k, "recall": rec_at_k(y, sc[m], k), "precision": prec_at_k(y, sc[m], k)}
                        for m in ORDER for k in kk])
    cap.to_csv(REP / "recall_precision_by_k.csv", index=False, float_format="%.4f")

    # ---- what sits at the very top of the unsupervised lists (post-hoc diagnostic) ----
    df_all = pd.read_parquet(PROC); tr = df_all[df_all.period == "train"]
    a99 = float(tr.Amount.quantile(0.99))
    diag = {"train_amount_p99": round(a99, 2), "test_amount_median": float(s.Amount.median()),
            "test_fraud_amount_median": float(s.Amount[y == 1].median())}
    for m in DETECTORS + ["Ensemble C", "z-score rule"]:
        t = top_idx(sc[m], K_MAIN)
        diag[m] = {"top100_frauds": int(y[t].sum()), "top100_amount_median": round(float(np.median(amt[t])), 2),
                   "top100_share_amount_above_train_p99": round(float((amt[t] > a99).mean()), 2),
                   "rank_of_first_fraud": int(np.flatnonzero(y[np.argsort(-sc[m], kind="stable")])[0]) + 1}
    (REP / "top100_diagnostic.json").write_text(json.dumps(diag, indent=1))
    fig, ax = plt.subplots(figsize=(6.4, 3.8))
    for m, c, ls in [("z-score rule", "#9c9c9c", "--"), ("Logistic (supervised)", "#f47230", "-"), ("LOF", "#6a4ce2", "-"),
                     ("One-Class SVM", "#ee7fac", "-"), ("Isolation Forest", "#257de0", "-"), ("Autoencoder", "#f2a600", "-"),
                     ("Ensemble C", "#00b894", "-")]:
        g = cap[cap.model == m]
        ax.plot(g.k, g.recall, color=c, ls=ls, marker="o", ms=3, lw=2 if m in ("Ensemble C", "Logistic (supervised)") else 1.3, label=m)
    ax.axvline(K_MAIN, color="#666666", lw=0.8, ls=":"); ax.text(K_MAIN, 1.0, " k=100", fontsize=7, color="#666666", va="top")
    ax.set_xscale("log"); ax.set_xlabel("alerts reviewed in the test period (k, log scale)"); ax.set_ylabel("recall (share of test frauds caught)")
    ax.set_ylim(0, 1.02); ax.legend(fontsize=7, frameon=False, loc="lower right")
    save(fig, "fig6_recall_by_k.png")

    meta = {"test_hours": round(float(test_hours), 2), "k_day": k_day, "test_rows": int(len(s)), "test_frauds": int(y.sum()),
            "fraud_rate": float(y.mean()), "best_single_B_on_val": best_b_val, "best_single_B_on_test": best_b_test,
            "review_cost_eur": REVIEW_COST}
    (REP / "analysis_meta.json").write_text(json.dumps(meta, indent=1))
    figures(s, sc, y, main_t, jac, sav, k_day)
    print(json.dumps(diag, indent=1)); print(main_t[["model", "roc_auc", "pr_auc", "pr_auc_lo", "pr_auc_hi", "p@50", "p@100", "p@100_lo", "p@100_hi",
                  "p@200", f"p@{k_day}", "r@100", "saving@100"]].round(3).to_string(index=False))
    print(hyp.round(4).to_string(index=False))
    print(json.dumps(ov, indent=1)); print(meta)


def figures(s, sc, y, main_t, jac, sav, k_day):
    # fig1: transactions and frauds per hour, with the split
    df = pd.read_parquet(PROC)
    h = df.groupby("hour_abs").agg(n=("Class", "size"), f=("Class", "sum"))
    fig, ax = plt.subplots(2, 1, figsize=(7.5, 4.2), sharex=True)
    ax[0].bar(h.index, h.n, color="#257de0", width=0.85); ax[0].set_ylabel("transactions / hour")
    ax[1].bar(h.index, h.f, color="#ec4647", width=0.85); ax[1].set_ylabel("frauds / hour")
    for a in ax:
        for name, col in [("val", "#f2a600"), ("test", "#00b894")]:
            g = df[df["sub"] == name]
            a.axvspan(g.Time.min() / 3600, g.Time.max() / 3600, color=col, alpha=0.12, lw=0)
    ax[0].set_ylim(0, h.n.max() * 1.25)
    ax[0].text(df[df["sub"] == "val"].Time.min() / 3600, h.n.max() * 1.22, "val", fontsize=8, color="#666666", va="top")
    ax[0].text(df[df["sub"] == "test"].Time.mean() / 3600, h.n.max() * 1.22, "test", fontsize=8, color="#666666", va="top", ha="center")
    ax[1].set_xlabel("hours since first transaction (fit = unshaded left part; 1-hour gaps between periods)")
    save(fig, "fig1_transactions_frauds_by_hour.png")

    # fig2: precision-recall curves on test
    fig, ax = plt.subplots(figsize=(6.2, 4.2))
    show = [("z-score rule", "#9c9c9c", "--"), ("Amount rule", "#c8c8c8", ":"), ("Logistic (supervised)", "#f47230", "-"),
            ("LOF", "#6a4ce2", "-"), ("One-Class SVM", "#ee7fac", "-"), ("Isolation Forest", "#257de0", "-"),
            ("Autoencoder", "#f2a600", "-"), ("Ensemble C", "#00b894", "-")]
    for m, c, ls in show:
        p, r, _ = precision_recall_curve(y, sc[m])
        ax.plot(r, p, color=c, ls=ls, lw=2 if m in ("Ensemble C", "Logistic (supervised)") else 1.3,
                label=f"{m} (AP {average_precision_score(y, sc[m]):.3f})")
    ax.axhline(y.mean(), color="#666666", lw=0.8, ls=":")
    ax.text(0.99, y.mean() + 0.01, f"random = fraud rate {y.mean():.4f}", ha="right", fontsize=7, color="#666666")
    ax.set_xlabel("recall"); ax.set_ylabel("precision"); ax.set_ylim(0, 1.02)
    ax.legend(fontsize=7, frameon=False, loc="upper right")
    save(fig, "fig2_pr_curves.png")

    # fig3: precision@100 with 95% CI, by group
    t = main_t.set_index("model").loc[ORDER]
    fig, ax = plt.subplots(figsize=(7.2, 3.6))
    xs = np.arange(len(t))
    ax.bar(xs, t["p@100"], color=[COL[GROUP[m]] for m in t.index], width=0.65)
    ax.errorbar(xs, t["p@100"], yerr=[t["p@100"] - t["p@100_lo"], t["p@100_hi"] - t["p@100"]],
                fmt="none", ecolor="#191919", elinewidth=0.9, capsize=3)
    for x, v, hi in zip(xs, t["p@100"], t["p@100_hi"]):
        ax.text(x, hi + 0.02, f"{v:.2f}", ha="center", fontsize=7.5, color="#191919")
    ax.set_xticks(xs, [m.replace(" (supervised)", "\n(supervised)").replace("Isolation Forest", "Isolation\nForest")
                       .replace("One-Class SVM", "One-Class\nSVM") for m in t.index], fontsize=7.5)
    ax.set_ylabel("precision@100 (test, 95% hour-block CI)"); ax.set_ylim(0, 1.1); ax.grid(axis="x", visible=False)
    from matplotlib.patches import Patch
    ax.legend([Patch(color=COL[g]) for g in COL], ["A baseline", "A supervised reference", "B unsupervised", "C ensemble"],
              fontsize=7, frameon=False, loc="upper left", ncol=4)
    save(fig, "fig3_precision_at_100.png")

    # fig4: Jaccard of top-100 lists
    fig, ax = plt.subplots(figsize=(4.6, 3.8))
    im = ax.imshow(jac.values.astype(float), cmap="Blues", vmin=0, vmax=1)
    ax.set_xticks(range(4), [d.replace(" ", "\n", 1) for d in DETECTORS], fontsize=7.5)
    ax.set_yticks(range(4), DETECTORS, fontsize=7.5); ax.grid(False)
    for i in range(4):
        for j in range(4):
            v = jac.values[i, j]
            ax.text(j, i, f"{v:.2f}", ha="center", va="center", fontsize=8, color="white" if v > 0.6 else "#191919")
    fig.colorbar(im, ax=ax, fraction=0.046, label="Jaccard of top-100 alerts")
    save(fig, "fig4_top100_overlap.png")

    # fig5: net saving vs number of alerts
    fig, ax = plt.subplots(figsize=(6.4, 3.8))
    for m, c, ls in show:
        ax.plot(sav.index, sav[m], color=c, ls=ls, lw=2 if m in ("Ensemble C", "Logistic (supervised)") else 1.3, label=m)
    ax.axvline(k_day, color="#666666", lw=0.8, ls=":"); ax.text(k_day, ax.get_ylim()[1], f" k={k_day}\n (100 per 24h)",
                                                               fontsize=7, color="#666666", va="top")
    ax.axhline(0, color="#666666", lw=0.8)
    ax.set_xlabel("alerts reviewed in the test period (k)"); ax.set_ylabel(f"net saving (EUR, review cost {REVIEW_COST:.0f}/alert)")
    ax.legend(fontsize=7, frameon=False, ncol=2)
    save(fig, "fig5_net_saving.png")


if __name__ == "__main__":
    main()
