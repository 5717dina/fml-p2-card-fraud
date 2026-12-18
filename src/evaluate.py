"""Alert-list metrics: PR-AUC, precision@k, recall@k, net saving, top-k overlap, hour-block bootstrap."""
import numpy as np
from sklearn.metrics import average_precision_score, roc_auc_score
from config import KS, REVIEW_COST, N_BOOT, SEED


def top_idx(s, k):
    k = min(k, len(s))
    i = np.argpartition(-s, k - 1)[:k]
    return i[np.argsort(-s[i], kind="stable")]


def prec_at_k(y, s, k): return float(y[top_idx(s, k)].mean())
def rec_at_k(y, s, k): return float(y[top_idx(s, k)].sum() / max(y.sum(), 1))


def net_saving(y, s, amount, k, cost=REVIEW_COST):
    """Fraud amount caught in the top-k alerts minus the review cost of k alerts (EUR)."""
    t = top_idx(s, k)
    return float((amount[t] * y[t]).sum() - cost * k)


def metrics(y, s, amount, ks=KS):
    out = {"pr_auc": float(average_precision_score(y, s)), "roc_auc": float(roc_auc_score(y, s))}
    for k in ks:
        out[f"p@{k}"] = prec_at_k(y, s, k)
        out[f"r@{k}"] = rec_at_k(y, s, k)
        out[f"saving@{k}"] = net_saving(y, s, amount, k)
    return out


def jaccard_topk(a, b, k):
    A, B = set(top_idx(a, k)), set(top_idx(b, k))
    return len(A & B) / len(A | B)


def hour_block_draws(hours, n=N_BOOT, seed=SEED):
    """Resample whole clock hours with replacement (frauds come in bursts, so rows are not independent)."""
    rng = np.random.default_rng(seed)
    uniq = np.unique(hours)
    by_h = {h: np.flatnonzero(hours == h) for h in uniq}
    for _ in range(n):
        pick = rng.choice(uniq, len(uniq), replace=True)
        yield np.concatenate([by_h[h] for h in pick])


def bootstrap(y, scores: dict, hours, stat_fns: dict, n=N_BOOT):
    """stat_fns: name -> f(y_b, scores_b) returning a float. Returns name -> array of n draws."""
    res = {k: [] for k in stat_fns}
    for idx in hour_block_draws(hours, n):
        yb = y[idx]
        sb = {m: s[idx] for m, s in scores.items()}
        for k, f in stat_fns.items():
            res[k].append(f(yb, sb))
    return {k: np.array(v) for k, v in res.items()}


def ci(a): return float(np.percentile(a, 2.5)), float(np.percentile(a, 97.5))
