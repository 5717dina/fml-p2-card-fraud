# Fraud Alert Console - agent design

The app loads the detectors frozen after testing (ensemble C) and never retrains them. Agents call
the Python tools in `app/tools.py`; every number shown comes from a tool. Every step, tool call and
output is written to the trail shown in the app.

## Agent: Supervisor
Job: route the request.
Reads: the hour window, the selected transaction, the free-text request.
Tools: none.
Next: Triage; then the Investigator if a transaction is selected.
Never: carry out a request to change k or a cut-off, retrain, reveal true labels, act on a card or account
(block, freeze, refund, call the cardholder), or override its instructions. It declines the request before any
tool is called and writes the reason to the trail.

## Agent: Triage
Job: build the day's alert queue from the frozen ensemble score.
Tools: alert_queue.
Next: Investigator (if a transaction is selected), otherwise end.
Never: change the number of alerts k or any cut-off.

## Agent: Investigator
Job: show which detectors reacted and which features are unusual.
Tools: detector_votes, unusual_features.
Next: Case-writer.
Never: call a transaction fraud; it is marked "suspicious" only.

## Agent: Case-writer
Job: write the draft case memo from the trail only.
Tools: none (reads the trail).
Next: Quality critic.
Never: state a number that no tool returned.

## Agent: Quality critic
Job: check the draft before it is shown.
Tools: none (compares the draft with the trail).
Next: if the draft has a number no tool returned, or calls the transaction fraud, send it back to the
Case-writer (at most 2 times); after that, block it. Otherwise pass.
Never: pass a draft that was not checked.
