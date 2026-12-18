# Prompt log (P2)

This log lists the prompts I gave Claude Code during the project, in time order (dates in UTC). I wrote most prompts in Korean. Here they are translated into English and trimmed (typos, filler and small talk removed) without changing what I asked. Each **Claude** line is a one-line summary of what came back, and **Decision** is what I did with it. The brief's model prompts are placed at the stage where they apply, marked **Brief prompt**, with where that work was done.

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

**Brief prompt:** Set up the folder as a Python project (data, src, models, app, tests, figures, report), write the course rules into CLAUDE.md, create a venv, .gitignore and .env.example.  
**Done here:** Folder layout, CLAUDE.md rules, .gitignore and .env.example in the repository.

**Brief prompt:** Build a producer-reviewer team: data-engineer, ml-modeler, leakage-auditor, agent-engineer, app-builder, report-writer.  
**Done here:** .claude/agents/ (six agents) and .claude/skills/reproduce.

**Brief prompt:** Fetch the card-fraud data (OpenML 1597), report shape, fraud rate and Time range, split 70/30 in time order, fit the scaler on train only.  
**Done here:** First run. CSV fetched outside the cloud because OpenML was blocked; 1-hour gaps added; scaler fit on train only.

**Brief prompt:** Show the first and last 5 rows, the shape and missing values; open each saved figure and say if anything looks suspicious.  
**Done here:** Data summary and figure checks in the first run.


**2026-12-11**  
**Me:** Go ahead with P2.  
**Claude:** Time-ordered split with 1-hour gaps, unsupervised detectors (Isolation Forest, LOF, One-Class SVM, autoencoder and their ensemble) and a logistic regression baseline. Logistic PR-AUC 0.745 and precision@100 0.72. The detectors reach ROC-AUC ~0.95 but find almost no fraud in their top 100, because the top anomalies are large legitimate payments.

**2026-12-17**  
**Me:** Did anything improve in P2?  
**Claude:** No. LOF is the only detector with some fraud in its top 100 (12). The supervised baseline stays clearly ahead.

## 3. App and agents

**Brief prompt:** Write app/agents.md from the brief's agent table: job, inputs, tools, next step, what it must never do.  
**Done here:** app/agents.md.

**Brief prompt:** Implement agents.md in LangGraph, show one demo trail, and list anything that could not be implemented.  
**Done here:** app/agents.py; the agent trail is visible in the app.

**Brief prompt:** Open the deployed app, run tests/scenarios.md and check each answer against report/.  
**Done here:** tests/scenarios.md (ten scenarios, three hostile), 10 / 10 passed.


**2026-12-17**  
**Me:** Do we have to build an app, and what steps are left?  
**Claude:** Yes, the brief requires a deployed app with agents. Remaining checklist.

**2026-12-18**  
**Me:** Does P2 also need an app? P2 has to be submitted too.  
**Claude:** Built the P2 app in the same style as P8 (hour slider, alert queue, analyst memo, agent trail, Confirm/Dismiss).  
**Decision:** Deployed it on Streamlit Cloud.

## 4. Report

**Brief prompt:** Ask the leakage-auditor to list every place where future information could reach a feature, label, scaler or hyperparameter.  
**Done here:** report/leakage_audit.md, all checks passed.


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
