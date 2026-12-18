---
name: reproduce
description: Rebuild the main result tables and figures of the P2 card-fraud alerts (ULB credit card data) project from the raw data.
---

1. Put the raw data where src/config.py expects it (see README).
2. Install the pinned packages: `pip install -r requirements.txt`.
3. Run `python src/run_experiment.py && python src/analysis.py`.
4. Compare report/main_table.csv with the table in the README. Seeds are fixed, so the numbers should match.
5. Run `python tests/test_scenarios.py`; all 10 scenarios should pass.
