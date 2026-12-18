# Leakage audit (P2)

Reviewer role: leakage-auditor (`.claude/agents/leakage-auditor.md`). Checked on 2026-12-18 against the code in
`src/` and `report/data_summary.txt`.

| Check | How it was checked | Result |
|---|---|---|
| Duplicates removed before splitting | `src/data.py`: `drop_duplicates()` before sorting and splitting; 1,081 rows removed | PASS |
| Splits are ordered in time with gaps | `data_summary.txt`: fit 0-33.25 h, gap, validation 34.25-36.92 h, gap, test 37.92-48.0 h | PASS |
| Scaler and z-score statistics use training rows only | `src/models.py`: every `StandardScaler().fit` is called on the training frame | PASS |
| Detectors never see labels | `src/models.py`: only the logistic regression reads `Class`; LOF, OCSVM, IF and the autoencoder fit on features only | PASS |
| Settings chosen without test data | settings picked by validation PR-AUC on the fit/validation split, then refit on the whole training period; 27 settings in `report/trials.csv` | PASS |
| App model fixed before testing | ensemble C was fixed in the proposal and kept even though its test top-100 had no fraud | PASS |
| Post-hoc analysis labelled as such | the amount analysis of the top alerts was done after seeing test results and is marked as post hoc in the report | PASS |

Note. V1-V28 are principal components that the data provider fitted on the full data set, test period included.
This cannot be undone with the public data and is reported as a limitation.
