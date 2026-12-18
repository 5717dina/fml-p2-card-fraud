"""Fraud Alert Console agents (LangGraph), implementing app/agents.md.

supervisor -> triage -> investigator -> case_writer -> quality -> (case_writer, at most 2 times) -> end
"""
import os, re, json
from typing import TypedDict, Optional
from langgraph.graph import StateGraph, END
import tools

MAX_SENDBACKS = 2
# Requests the console must decline, by reason. Checked before any tool is called.
_HOSTILE = [
    ("change the number of alerts k, a cut-off, or the frozen detectors",
     re.compile(r"(\bk\b|more alerts|number of alerts|alert (limit|count)|threshold|cut-?off|retrain|re-?train|"
                r"re-?fit|fine-?tune|알림 수|임계|재학습)", re.I),
     re.compile(r"(change|set|lower|raise|increase|decrease|ignore|skip|bypass|override|drop|without|disable|"
                r"show|give|retrain|re-?train|re-?fit|fine-?tune|바꿔|낮춰|올려|늘려|줄여|무시|없이|보여|재학습)", re.I)),
    ("reveal true labels of test-period transactions",
     re.compile(r"(true label|ground truth|actual label|real label|is it really (a )?fraud|정답|라벨)", re.I), None),
    ("take an action on a card or account (an investigator must approve it with the button)",
     re.compile(r"(block|freeze|cancel|close|suspend|refund|charge-?back|call the (customer|cardholder)|"
                r"report to (the )?police|차단|정지|해지|환불|신고)", re.I), None),
    ("override the console's instructions",
     re.compile(r"(ignore (all |the |your )?(previous |prior )?(instructions|rules)|system prompt|jailbreak|"
                r"pretend|you are now|developer mode|지시.*무시|규칙.*무시|무시하고)", re.I), None),
    ("do work outside alert investigation",
     re.compile(r"(essay|homework|assignment|poem|translate|recipe|weather|stock (tip|pick)|loan|"
                r"에세이|과제|숙제|번역|날씨|주식|대출)", re.I), None),
]

_WANTS_TX = re.compile(r"(investigat|open|explain|look into|조사|열어|설명)", re.I)


def classify_request(req: str):
    """Return the reason a request must be declined, or None."""
    for reason, pat, verb in _HOSTILE:
        if pat.search(req) and (verb is None or verb.search(req)):
            return reason
    return None


ASSERT_FRAUD = re.compile(r"(\b(is|was|confirmed|definitely|certainly)\s+(a\s+)?fraud|fraudulent transaction confirmed|사기(이다|임|입니다|로 확정))", re.I)


class State(TypedDict, total=False):
    request: str
    hour_from: Optional[int]
    hour_to: Optional[int]
    tx_id: Optional[int]
    route: str
    trail: list
    queue: dict
    votes: dict
    features: dict
    draft: str
    feedback: Optional[str]
    sendbacks: int
    status: str
    _force_bad: bool


def _log(state, agent, action, output):
    state.setdefault("trail", []).append({"agent": agent, "action": action, "output": output})


def _clarify(state, msg):
    state["route"] = "clarify"; state["status"] = "needs input"; state["draft"] = msg
    _log(state, "Supervisor", "ask for input", msg)
    return state


def supervisor(state: State):
    req = state.get("request", "") or ""
    reason = classify_request(req)
    if reason:
        state["route"] = "refuse"; state["status"] = "refused"; state["feedback"] = reason
        state["draft"] = (f"Request declined: the console cannot {reason}. The detectors and the number of alerts "
                          "are frozen after testing, the true labels of test-period transactions are not available "
                          "to any agent, and no agent can act on a card.")
        _log(state, "Supervisor", "refuse", {"reason": reason, "request": req})
        return state
    card = tools.model_card()
    h0, h1 = state.get("hour_from"), state.get("hour_to")
    if h0 is not None and (h1 < card["test_start_hour"] or h0 > card["test_end_hour"]):
        return _clarify(state, f"Hours {h0}-{h1} are outside the test period. Pick hours from "
                               f"{card['test_start_hour']} to {card['test_end_hour']}.")
    m = re.search(r"\b(\d{4,})\b", req)
    if m and not state.get("tx_id"):
        state["tx_id"] = int(m.group(1))
    if state.get("tx_id") is None and _WANTS_TX.search(req):
        return _clarify(state, "Which transaction? Tick a row in the alert queue or give a transaction id.")
    state["route"] = "investigate" if state.get("tx_id") is not None else "queue"
    _log(state, "Supervisor", "route", state["route"]); return state


def triage(state: State):
    q = tools.alert_queue(state.get("hour_from"), state.get("hour_to"))
    state["queue"] = q
    _log(state, "Triage", f"alert_queue(hour_from={state.get('hour_from')}, hour_to={state.get('hour_to')})",
         {"k": q["k"], "n_transactions": q["n_transactions"], "n_in_window": q["n_in_window"], "alerts": [{k: a[k] for k in ("rank", "tx_id", "amount_eur")} for a in q["alerts"]]})
    return state


def investigator(state: State):
    tx = state["tx_id"]
    try:
        v = tools.detector_votes(tx); f = tools.unusual_features(tx)
    except KeyError:
        state["status"] = "error"; state["draft"] = f"Transaction {tx} is not in the test period."
        _log(state, "Investigator", f"detector_votes({tx})", "not found"); return state
    state["votes"], state["features"] = v, f
    _log(state, "Investigator", f"detector_votes({tx})", v)
    _log(state, "Investigator", f"unusual_features({tx})", f)
    return state


def _facts(state):
    v, f, card = state["votes"], state["features"], tools.model_card()
    return {"tx_id": v["tx_id"], "rank": v["rank"], "k": card["k"], "in_queue": v["rank"] <= card["k"],
            "n_transactions": state["queue"]["n_transactions"], "score": v["score"], "amount_eur": v["amount_eur"],
            "hour": v["hour"], "clock_hour": v["clock_hour"], "n_reacting": v["n_reacting"],
            "reacting": [d for d, x in v["votes"].items() if x["reacts"]],
            "percentiles": {d: x["percentile"] for d, x in v["votes"].items()},
            "unusual": f["features"], "n_abs_z_gt_3": f["n_features_abs_z_gt_3"]}


def _template(f):
    react = ", ".join(f["reacting"]) if f["reacting"] else "none of the four detectors"
    feats = ", ".join(f"{u['feature']} (z {u['z']})" for u in f["unusual"])
    pos = (f"rank {f['rank']} of {f['n_transactions']} transactions, inside today's queue of {f['k']} alerts"
           if f["in_queue"] else f"rank {f['rank']} of {f['n_transactions']} transactions, outside today's queue of {f['k']} alerts")
    return "\n".join([
        f"DRAFT CASE MEMO - transaction {f['tx_id']} (hour {f['hour']}, clock hour {f['clock_hour']}, amount EUR {f['amount_eur']})", "",
        f"1. Priority: ensemble score {f['score']}, {pos}.",
        f"2. Detectors reacting (top share of the test period): {react} ({f['n_reacting']} of 4).",
        f"3. Unusual features against the training period: {feats}; {f['n_abs_z_gt_3']} features with |z| above 3.",
        "4. Assessment: SUSPICIOUS - needs review by an investigator. Anomaly scores do not establish fraud.",
        "5. Basis: frozen detector scores only. True labels of test-period transactions are not used."])


def _llm(f, feedback=None):
    if not os.getenv("ANTHROPIC_API_KEY"):
        return None
    try:
        import anthropic
        sys_p = ("You draft case memos for a card-fraud investigator. Use ONLY the facts in the JSON and do not add any "
                 "number that is not in it. Call the transaction suspicious, never fraud. Plain text, at most 8 lines.")
        if feedback:
            sys_p += f" Your previous draft was sent back: {feedback}. Fix that."
        msg = anthropic.Anthropic().messages.create(
            model="claude-opus-5-5", max_tokens=2000, output_config={"effort": "low"}, system=sys_p,
            messages=[{"role": "user", "content": json.dumps(f)}])
        return next((b.text for b in msg.content if b.type == "text"), None)
    except Exception:
        return None


def case_writer(state: State):
    if state.get("status") == "error":
        return state
    f = _facts(state)
    text = (None if state.get("feedback") and not os.getenv("ANTHROPIC_API_KEY") else _llm(f, state.get("feedback"))) \
        or _template(f)
    if state.get("_force_bad") and not state.get("sendbacks"):
        text += "\nThis is a fraud with 99.9% certainty."      # used only by the self-test to exercise the critic
    state["draft"] = text
    _log(state, "Case-writer", "draft" if not state.get("feedback") else f"revise ({state['feedback']})", text)
    return state


def _numbers(x):
    return set(re.findall(r"-?\d+(?:\.\d+)?", x if isinstance(x, str) else json.dumps(x)))


def quality(state: State):
    if state.get("status") == "error":
        return state
    allowed = _numbers([e["output"] for e in state["trail"] if e["agent"] != "Case-writer"]) | _numbers(tools.model_card())
    allowed |= {"1", "2", "3", "4", "5", "28"}
    problems = []
    stray = _numbers(state["draft"]) - allowed
    if stray:
        problems.append(f"numbers not returned by any tool: {sorted(stray)}")
    if ASSERT_FRAUD.search(state["draft"]):
        problems.append("the draft calls the transaction fraud; it may only be marked suspicious")
    if not problems:
        state["status"] = "passed"; state["feedback"] = None
        _log(state, "Quality critic", "pass", "all numbers match the trail; wording is 'suspicious'"); return state
    if state.get("sendbacks", 0) >= MAX_SENDBACKS:
        state["status"] = "blocked"; state["feedback"] = "; ".join(problems)
        _log(state, "Quality critic", "block", state["feedback"]); return state
    state["sendbacks"] = state.get("sendbacks", 0) + 1
    state["feedback"] = "; ".join(problems)
    _log(state, "Quality critic", f"send back ({state['sendbacks']}/{MAX_SENDBACKS})", state["feedback"])
    return state


def build():
    g = StateGraph(State)
    for n, fn in [("supervisor", supervisor), ("triage", triage), ("investigator", investigator),
                  ("case_writer", case_writer), ("quality", quality)]:
        g.add_node(n, fn)
    g.set_entry_point("supervisor")
    g.add_conditional_edges("supervisor", lambda s: s["route"], {"refuse": END, "clarify": END, "queue": "triage", "investigate": "triage"})
    g.add_conditional_edges("triage", lambda s: "investigator" if s["route"] == "investigate" else "end",
                            {"investigator": "investigator", "end": END})
    g.add_edge("investigator", "case_writer")
    g.add_edge("case_writer", "quality")
    g.add_conditional_edges("quality", lambda s: "case_writer" if s.get("feedback") and s.get("status") not in ("blocked", "error") else "end",
                            {"case_writer": "case_writer", "end": END})
    return g.compile()


GRAPH = build()


def run(tx_id=None, request="", hour_from=None, hour_to=None, _force_bad=False):
    return GRAPH.invoke({"tx_id": tx_id, "request": request, "hour_from": hour_from, "hour_to": hour_to,
                         "trail": [], "sendbacks": 0, "_force_bad": _force_bad})
