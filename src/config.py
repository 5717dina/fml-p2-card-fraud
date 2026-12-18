"""Project settings (P2 card-fraud alerts). Every choice that the proposal marks [내 선택] is here."""
import os
from pathlib import Path

ROOT = Path(os.getenv("P2_ROOT", Path(__file__).resolve().parents[1]))
RAW = ROOT / "data" / "creditcard.csv.gz"
PROC = ROOT / "data" / "processed.parquet"
FIG = ROOT / "figures"
REP = ROOT / "report"
MOD = ROOT / "models"
APP = ROOT / "app" / "data"

SEED = 42
TRAIN_FRAC = 0.70      # brief: first 70% in time order = train, last 30% = test
VAL_FRAC = 0.15        # last 15% of the train period = validation [내 선택]
GAP_SEC = 3600         # 1-hour embargo between periods [내 선택]

V_COLS = [f"V{i}" for i in range(1, 29)]
FEATURES = V_COLS + ["log_amount", "hour"]
Z_COLS = V_COLS + ["log_amount"]          # columns checked one by one by the z-score rule

KS = (50, 100, 200)
K_MAIN = 100           # alerts the team can review per day
REVIEW_COST = 5.0      # EUR per alert reviewed [가정]
N_BOOT = int(os.getenv("N_BOOT", 1000))

# subsample sizes for the slower detectors (fitted on unlabelled training rows only)
LOF_FIT_N = 40_000
OCSVM_FIT_N = 10_000

for d in (FIG, REP, MOD, APP):
    d.mkdir(parents=True, exist_ok=True)
