"""Baselines A, unsupervised detectors B and the rank ensemble C.

Every scorer returns a score where higher = more suspicious.
Detectors B never see labels: they are fitted on the (unlabelled) training rows.
"""
import warnings
import numpy as np
import torch
from torch import nn
from scipy.stats import rankdata
from sklearn.preprocessing import StandardScaler
from sklearn.linear_model import LogisticRegression
from sklearn.ensemble import IsolationForest
from sklearn.neighbors import LocalOutlierFactor
from sklearn.svm import OneClassSVM
warnings.filterwarnings("ignore", category=FutureWarning)
from config import SEED, FEATURES, Z_COLS, LOF_FIT_N, OCSVM_FIT_N


def _sub(X, n, seed=SEED):
    if len(X) <= n:
        return X
    idx = np.random.default_rng(seed).choice(len(X), n, replace=False)
    return X[np.sort(idx)]


# ---------------- A: baselines ----------------
class RandomAlerts:
    name = "Random alerts"
    def fit(self, df): return self
    def score(self, df): return np.random.default_rng(SEED).random(len(df))


class ZScoreRule:
    """Each column checked on its own: score = max_j |z_j| (mean/sd from training rows)."""
    name = "z-score rule"
    def fit(self, df):
        self.mu, self.sd = df[Z_COLS].mean(), df[Z_COLS].std(ddof=0)
        return self
    def score(self, df):
        return ((df[Z_COLS] - self.mu) / self.sd).abs().max(axis=1).values


class AmountRule:
    name = "Amount rule"
    def fit(self, df): return self
    def score(self, df): return df.Amount.values.astype(float)


class Logistic:
    """Supervised reference: uses training labels."""
    name = "Logistic (supervised)"
    def __init__(self, C=1.0): self.C = C
    def fit(self, df):
        self.sc = StandardScaler().fit(df[FEATURES])
        self.m = LogisticRegression(C=self.C, class_weight="balanced", max_iter=2000, random_state=SEED)
        self.m.fit(self.sc.transform(df[FEATURES]), df.Class.values)
        return self
    def score(self, df): return self.m.decision_function(self.sc.transform(df[FEATURES]))


# ---------------- B: unsupervised detectors ----------------
class _Unsup:
    def _X(self, df): return self.sc.transform(df[FEATURES]).astype(np.float32)
    def fit(self, df):
        self.sc = StandardScaler().fit(df[FEATURES])
        self._fit(self._X(df)); return self


class IForest(_Unsup):
    name = "Isolation Forest"
    def __init__(self, n_estimators=200, max_samples=256): self.p = dict(n_estimators=n_estimators, max_samples=max_samples)
    def _fit(self, X):
        self.m = IsolationForest(**self.p, random_state=SEED, n_jobs=-1).fit(X)
    def score(self, df): return -self.m.score_samples(self._X(df))


class LOF(_Unsup):
    name = "LOF"
    def __init__(self, n_neighbors=20): self.p = dict(n_neighbors=n_neighbors)
    def _fit(self, X):
        self.m = LocalOutlierFactor(**self.p, novelty=True, n_jobs=-1).fit(_sub(X, LOF_FIT_N))
    def score(self, df): return -self.m.score_samples(self._X(df))


class OCSVM(_Unsup):
    name = "One-Class SVM"
    def __init__(self, nu=0.01, gamma="scale"): self.p = dict(nu=nu, gamma=gamma)
    def _fit(self, X):
        self.m = OneClassSVM(kernel="rbf", **self.p).fit(_sub(X, OCSVM_FIT_N))
    def score(self, df):
        X = self._X(df)
        return -np.concatenate([self.m.decision_function(X[i:i + 20000]) for i in range(0, len(X), 20000)])


class AE(_Unsup):
    name = "Autoencoder"
    def __init__(self, bottleneck=8, epochs=20, hidden=20, lr=1e-3, batch=512):
        self.p = dict(bottleneck=bottleneck, epochs=epochs, hidden=hidden, lr=lr, batch=batch)
    def _fit(self, X):
        torch.manual_seed(SEED); np.random.seed(SEED)
        d, h, b = X.shape[1], self.p["hidden"], self.p["bottleneck"]
        self.net = nn.Sequential(nn.Linear(d, h), nn.ReLU(), nn.Linear(h, b), nn.ReLU(),
                                 nn.Linear(b, h), nn.ReLU(), nn.Linear(h, d))
        opt = torch.optim.Adam(self.net.parameters(), lr=self.p["lr"])
        Xt = torch.from_numpy(X)
        g = torch.Generator().manual_seed(SEED)
        for _ in range(self.p["epochs"]):
            perm = torch.randperm(len(Xt), generator=g)
            for i in range(0, len(Xt), self.p["batch"]):
                xb = Xt[perm[i:i + self.p["batch"]]]
                opt.zero_grad(); loss = ((self.net(xb) - xb) ** 2).mean(); loss.backward(); opt.step()
        self.net.eval()
    def recon_error(self, df):
        X = torch.from_numpy(self._X(df))
        with torch.no_grad():
            return ((self.net(X) - X) ** 2).numpy()
    def score(self, df): return self.recon_error(df).mean(axis=1)


# ---------------- C: rank ensemble ----------------
def rank_ensemble(score_list):
    """Each detector's score -> rank in [0,1] within the scored set; C = mean rank."""
    r = [rankdata(s) / len(s) for s in score_list]
    return np.mean(r, axis=0)


# grids searched on the validation block (fit on 'fit', judged on 'val' PR-AUC)
GRIDS = {
    "Logistic (supervised)": (Logistic, [dict(C=c) for c in (0.01, 0.1, 1.0, 10.0)]),
    "Isolation Forest": (IForest, [dict(n_estimators=n, max_samples=m) for n in (100, 300) for m in (256, 1024, 4096)]),
    "LOF": (LOF, [dict(n_neighbors=k) for k in (20, 50, 100)]),
    "One-Class SVM": (OCSVM, [dict(nu=nu, gamma=g) for nu in (0.01, 0.05) for g in ("scale", 0.01, 0.1)]),
    "Autoencoder": (AE, [dict(bottleneck=b, epochs=e) for b in (4, 8) for e in (10, 30)]),
}
DETECTORS = ["LOF", "One-Class SVM", "Isolation Forest", "Autoencoder"]
