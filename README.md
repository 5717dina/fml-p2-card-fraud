# P2 · Card-fraud alerts with unsupervised anomaly detection (ULB credit-card data)

Financial Machine Learning (QRM3007.01-00) final project.

**Live app:** https://fml-p2-card-fraud-zhwsbhwufimelqy9ht8bzw.streamlit.app

Question: when the investigation team can review only 100 alerts a day, do anomaly detectors trained without labels
(and their ensemble) catch more card fraud than classic rules, and how far are they from a supervised model?

## Layout
| Path | Content |
|---|---|
| `src/config.py` | split fractions (train 70% / test 30%, validation = last 15% of train, 1-hour gaps), k, review cost, seed |
| `src/data.py` | loads `data/creditcard.csv.gz`, removes 1,081 exact duplicates, builds features and the time split |
| `src/models.py` | A: random, z-score rule, amount rule, logistic (supervised); B: LOF, One-Class SVM, Isolation Forest, autoencoder; C: mean-rank ensemble |
| `src/evaluate.py` | PR-AUC, ROC-AUC, precision/recall@k, net saving, top-k Jaccard, hour-block bootstrap |
| `src/run_experiment.py` | grid on fit/validation, refit on train, scores the test period (`report/trials.csv`, `report/scores_test.parquet`) |
| `src/analysis.py` | main table, H1-H4, overlap, net saving, capacity curve, diagnostics, figures |
| `src/freeze.py` | writes the frozen ensemble's label-free outputs to `app/data/` |
| `app/` | Streamlit Fraud Alert Console + LangGraph agents (`agents.md`, `agents.py`, `tools.py`) |
| `figures/`, `report/` | PNG figures (150 dpi) and CSV/JSON result tables; `report/결과요약_KR.md` is the Korean summary |
| `tests/` | agent scenarios: `scenarios.md` (7 ordinary, 3 hostile) and `test_scenarios.py` (10/10 pass) |
| `report/prompt_log.md` | prompts used during the project |
| `report/leakage_audit.md` | leakage-auditor review of the results |
| `.claude/` | development team (data-engineer, ml-modeler, leakage-auditor, agent-engineer, app-builder, report-writer) and a `reproduce` skill |

## Reproduce
```bash
pip install -r requirements.txt
# data/creditcard.csv.gz: OpenML data_id 1597 (file 1673544) converted to CSV
#   sha256 97a60b72a798a5b28a39438aa4fd49eaf7c2b2a77443f5da7f0e1da739ecffb4
cd src
python data.py            # seconds
python run_experiment.py  # ~2 min on 4 CPU cores
python analysis.py        # ~2 min (1,000 bootstrap draws)
python freeze.py
cd .. && streamlit run app/streamlit_app.py
```
The app reads only `app/data/`; it never retrains and holds no true labels. On Streamlit Community Cloud the entrypoint is
`app/streamlit_app.py`, and `app/requirements.txt` holds its light dependencies (no torch).
Without a key the app runs in demo mode. The investigator's Confirm/Dismiss decisions are kept for the session only.
With `ANTHROPIC_API_KEY` set in `.env`, the Case-writer words the memo with Claude from tool facts only; without a key it
uses a fixed template. Either way the Quality critic checks every number against the tool outputs.

## Leakage guards
- Split by Time only; no random split and no cross-validation that mixes time. 1-hour gaps before validation and before test.
- Duplicates are removed before the split. Scalers, z-score statistics and every detector are fitted on training rows only.
- Detectors never see labels; labels choose settings on validation (fit on the first 85% of train) and evaluate the test period.
- Settings are chosen on validation PR-AUC; the test period is never used for a choice. All 27 tried settings are in `report/trials.csv`.
- Known limit: V1-V28 come from a PCA that the data provider fitted on the whole data set.
