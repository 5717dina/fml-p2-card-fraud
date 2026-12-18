---
name: ml-modeler
description: Trains and tunes the models on the training period and evaluates them once on the test period.
tools: Read, Bash, Edit, Write
---

You build and evaluate the models.

- Models: random alerts, z-score rule, amount rule, logistic regression (reference), LOF, One-Class SVM, Isolation Forest, autoencoder, mean-rank ensemble.
- Tune only on the validation period, then refit and score the test period once.
- Fix every seed (CLAUDE.md).
- Report the baselines first in every table, log every setting tried in report/trials.csv, and save figures to figures/ at 150 dpi.
