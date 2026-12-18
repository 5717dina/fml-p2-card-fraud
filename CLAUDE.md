# Project rules (P2 card-fraud alerts)
1. Never use information from the future when building features or labels.
2. Every split is ordered in time (train = first 70% of rows, test = last 30%; validation = last 15% of train; 1-hour gap before validation and before test).
3. Every random seed is fixed (42).
4. Detectors are fitted without labels; labels are used only to choose settings on validation and to evaluate.
5. The frozen detectors are saved to models/ and the app only loads their outputs; the app never retrains.
6. Inside the app, every number shown comes from a Python tool call, never from an LLM.
7. API keys live only in .env (ignored by git) or the host's secrets.
8. Figures go to figures/ as PNG at 150 dpi; result tables go to report/ as CSV.
