# Prompt log (P2)

This log lists the prompts I gave Claude Code during the project, in time order (dates in UTC). I wrote most prompts in Korean. Here they are translated into English and trimmed (typos, filler and small talk removed) without changing what I asked. Each **Claude** line is a one-line summary of what came back, and **Decision** is what I did with it.

## 1. Topic and proposal

**2026-12-03**  
**Me:** The final project brief is here [brief PDF link]. I need a 3-page proposal by tomorrow. Recommend a topic with reasons. I am working alone.  
**Claude:** Summarised the eight projects and recommended a few that fit one person.

**Me:** Compare P2 and P8 by difficulty and required work.  
**Claude:** Side-by-side comparison of data, models, app and agents for both.

**Me:** Write the proposal in the format of this PDF [reference proposal from another course], using its flow only as an overall frame.  
**Claude:** 3-page Korean proposal in that layout.

**2026-12-04**  
**Me:** I have to submit a proposal for two topics. Write the P2 proposal too.  
**Claude:** 3-page P2 proposal in the same format, Korean and English.

**Me:** The diagrams do not need to copy P8. Draw them to fit P2's own pipeline.  
**Claude:** Diagrams redrawn for the card-fraud pipeline.

## 2. Data, models and experiments

**2026-12-11**  
**Me:** Go ahead with P2.  
**Claude:** Time-ordered split with 1-hour gaps, unsupervised detectors (Isolation Forest, LOF, One-Class SVM, autoencoder and their ensemble) and a logistic regression baseline. Logistic PR-AUC 0.745 and precision@100 0.72. The detectors reach ROC-AUC ~0.95 but find almost no fraud in their top 100, because the top anomalies are large legitimate payments.

**2026-12-17**  
**Me:** Did anything improve in P2?  
**Claude:** No. LOF is the only detector with some fraud in its top 100 (12). The supervised baseline stays clearly ahead.

## 3. App and agents

**2026-12-17**  
**Me:** Do we have to build an app, and what steps are left?  
**Claude:** Yes, the brief requires a deployed app with agents. Remaining checklist.

**2026-12-18**  
**Me:** Does P2 also need an app? P2 has to be submitted too.  
**Claude:** Built the P2 app in the same style as P8 (hour slider, alert queue, analyst memo, agent trail, Confirm/Dismiss).  
**Decision:** Deployed it on Streamlit Cloud.

## 4. Report

**2026-12-18**  
**Me:** Write the table of contents for the P2 and P8 reports. For the app, add who would use it and what they get.  
**Claude:** Korean table of contents for both reports.

**Me:** Write the final report for each project. No sentence should read as AI-written.  
**Claude:** English report from the saved result tables.

**Me:** Use this file [term paper from another course] as the format only, in English.  
**Claude:** Report rebuilt in a two-column paper layout, 4 pages, with a PR curve added.

## 5. Demo

**2026-12-18**  
**Me:** I will record the demo myself. Tell me the order to show things in for the P8 and P2 apps.  
**Claude:** A 2-minute click order for each app.

## Appendix. The brief's prompts and where this project covers them

The brief gives a set of model prompts (setup, team, audit, evidence, agents, first data prompt). I did not paste them word for word. The table shows each one and where the same work was done in this project.

| Brief prompt (short) | Where it was done here |
|---|---|
| Step 1. Set up the folder, CLAUDE.md rules, venv, .gitignore, .env.example | Done as part of "carry out the project": src/, models/, app/, tests/, figures/, report/, CLAUDE.md with the course rules, .gitignore, .env.example |
| Step 2. Build a producer-reviewer team (data-engineer, ml-modeler, leakage-auditor, agent-engineer, app-builder, report-writer) | .claude/agents/ (six agents) and .claude/skills/reproduce, added when the repository was checked against the brief's deliverables |
| Ask the leakage-auditor to list every possible leak | report/leakage_audit.md |
| Show first/last 5 rows, shape, missing values | Data checks in the first project run (see report/ data summary) |
| Open the saved figure and describe it | Each figure was reviewed when the report and slides were written |
| Open the deployed app, run tests/scenarios.md, check against report/ | tests/scenarios.md, run with tests/test_scenarios.py (10 / 10) |
| Write app/agents.md from the brief's agent table | app/agents.md |
| Implement agents.md in LangGraph, show the trail, list gaps | app/agents.py (LangGraph); the trail is shown in the app |
| P2 first prompt: fetch_openml(1597), shape, fraud rate, Time range, 70/30 time split, scaler on train only | First run (2026-12-11). The CSV was fetched outside the cloud because OpenML was blocked. 70/30 time split with 1-hour gaps, scaler fit on train only, counts in report/counts_by_hour.csv |
