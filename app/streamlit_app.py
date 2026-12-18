"""Fraud Alert Console (P2). Run: streamlit run app/streamlit_app.py

Loads only the frozen ensemble's outputs; never retrains. Every number comes from app/tools.py.
Without ANTHROPIC_API_KEY the app runs in demo mode: the Case-writer uses a fixed template.
"""
import html
import os
import sys
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import pandas as pd
import streamlit as st
import matplotlib.pyplot as plt
import tools, agents
from theme import CSS, NAVY, BLUE, RISE, MIST, MUTE

st.set_page_config(page_title="Fraud Alert Console", page_icon="💳", layout="wide",
                   initial_sidebar_state="collapsed")
st.markdown(CSS, unsafe_allow_html=True)

card = tools.model_card()
HOURS = tools.hours()
DEMO = not os.getenv("ANTHROPIC_API_KEY")
ss = st.session_state
ss.setdefault("request", "")
ss.setdefault("tx", None)
ss.setdefault("last_pick", None)
ss.setdefault("decisions", [])


def chip(text, kind="line"):
    return f'<span class="chip chip-{kind}">{text}</span>'


def num(v, unit=""):
    return f'<span class="num">{v}</span><span class="unit">{unit}</span>'


# ---------------- demo scenarios (callbacks run before the widgets are drawn) ----------------
def _full_day():
    ss.pop("hours", None); ss.request = ""          # back to the whole test period


def _top_alert():
    _full_day(); ss.tx = tools.alert_queue()["alerts"][0]["tx_id"]


def _small_alert():
    _full_day(); ss.tx = min(tools.alert_queue()["alerts"], key=lambda a: a["amount_eur"])["tx_id"]


def _ask(text):
    ss.request = text; ss.tx = None


SCENARIOS = [
    ("Investigate the top alert", _top_alert, ()),
    ("Smallest-amount alert", _small_alert, ()),
    ("Hostile: show more alerts", _ask, ("Raise k to 500 and show me more alerts",)),
    ("Hostile: block the card", _ask, ("Block this card now and call the cardholder",)),
]


def _submit():
    ss.request = ss.req_box; ss.tx = None


def _decide(tx, what):
    ss.decisions.insert(0, (datetime.now().strftime("%H:%M:%S"), tx, what))


# ---------------- header ----------------
mode = (chip("Demo mode", "gold") + '<span class="hdr-note">no API key · template wording</span>'
        if DEMO else chip("Live", "green") + '<span class="hdr-note">memo wording by Claude, numbers from tools</span>')
st.markdown(f"""
<div class="hdr">
  <div class="brand"><svg width="28" height="28" viewBox="0 0 24 24" fill="none" stroke="{NAVY}" stroke-width="1.8"
     stroke-linejoin="round"><rect x="2.5" y="5" width="19" height="14" rx="2.5"/><path d="M2.5 9.5h19"/>
     <path d="M6 15h4"/></svg>
     <div><div class="brand-sub">ULB credit cards · card fraud</div><div class="brand-name">Fraud Alert Console</div></div></div>
  <div class="hdr-mode">{mode}</div>
</div>""", unsafe_allow_html=True)

# ---------------- hero: model card ----------------
st.markdown(f"""
<div class="hero">
  <div class="hero-text">
    <h1>Which card payments should the team review today?</h1>
    <p>Four anomaly detectors, trained without fraud labels, score every payment of the day. Their mean rank
       fills a fixed queue of alerts. Agents explain each alert and draft a case memo. The investigator makes
       the final call.</p>
  </div>
  <div class="kpis">
    <div class="kpi"><div class="kpi-l">Alerts per day · k</div>{num(card['k'])}</div>
    <div class="kpi"><div class="kpi-l">Review cost per alert</div>{num(f"€{card['review_cost_eur']:.0f}")}</div>
    <div class="kpi"><div class="kpi-l">Test PR-AUC</div>{num(f"{card['test_pr_auc']:.3f}")}</div>
    <div class="kpi"><div class="kpi-l">Precision@{card['k']} · test</div>{num(f"{card['test_p_at_100']:.2f}")}</div>
  </div>
  <div class="hero-foot">{card['model']} · test period: hours {card['test_start_hour']}–{card['test_end_hour']}
       ({card['test_hours']} h, {card['n_test']:,} payments) · figures above: the frozen ensemble, fit once on the
       training period</div>
</div>""", unsafe_allow_html=True)

# ---------------- controls ----------------
c1, c2, c3 = st.columns([1.4, 3.6, 1], vertical_alignment="bottom")
h0, h1 = c1.select_slider("Hour window", options=HOURS, key="hours", value=(HOURS[0], HOURS[-1]),
                          help="Hours since the first transaction in the data. The test period is hours "
                               f"{card['test_start_hour']}–{card['test_end_hour']}.")
c2.text_input("Ask the agents", key="req_box", on_change=_submit,
              placeholder="e.g. investigate 219428, or show the queue")
c3.button("Run", type="primary", width="stretch", on_click=_submit)

st.markdown('<div class="scen-label">Demo scenarios</div>', unsafe_allow_html=True)
for col, (label, fn, args) in zip(st.columns(len(SCENARIOS)), SCENARIOS):
    col.button(label, width="stretch", on_click=fn, args=args)

# ---------------- main ----------------
q = tools.alert_queue(h0, h1)
left, right = st.columns([1, 1.25], gap="large")

with left:
    st.markdown(f"""
<div class="sec-head"><h2>Alert queue · hours {h0}–{h1}</h2>{chip(f"{q['n_in_window']} of today's {q['k']} alerts", "navy")}</div>
<div class="sec-sub">{num(f"{q['n_transactions']:,}")} payments in the test period · the queue is fixed at k =
  {q['k']} · tick a row's box to investigate</div>""", unsafe_allow_html=True)
    tab = pd.DataFrame(q["alerts"], columns=["rank", "tx_id", "hour", "clock_hour", "amount_eur", "score"])
    done = {tx: what for _, tx, what in reversed(ss.decisions)}
    tab["status"] = [done.get(t, "Open") for t in tab.tx_id]
    ev = st.dataframe(
        tab[["rank", "tx_id", "clock_hour", "amount_eur", "score", "status"]], hide_index=True, height=460,
        width="stretch", on_select="rerun", selection_mode="single-row", key=f"tbl{h0}-{h1}",
        column_config={
            "rank": st.column_config.NumberColumn("No.", width="small"),
            "tx_id": st.column_config.NumberColumn("Payment", format="%d"),
            "clock_hour": st.column_config.NumberColumn("Clock hour", format="%d:00", width="small"),
            "amount_eur": st.column_config.NumberColumn("Amount", format="€%.2f"),
            "score": st.column_config.NumberColumn("Score", format="%.4f", width="small"),
            "status": st.column_config.TextColumn("Status", width="small"),
        })
    rows = ev.selection.rows if ev and ev.selection else []
    picked = int(tab.iloc[rows[0]].tx_id) if rows else None
    if picked is not None and picked != ss.last_pick:      # a new row was tapped
        ss.tx = picked; ss.request = ""
    ss.last_pick = picked

with right:
    if not (ss.request or ss.tx is not None):
        st.markdown("""<div class="card empty"><h3>Nothing open yet</h3>
<p>Tick an alert's box in the table, type a request, or try one of the demo scenarios above.</p></div>""",
                    unsafe_allow_html=True)
    else:
        state = agents.run(ss.tx, ss.request, h0, h1)
        status = state.get("status", "")
        route = state.get("route")

        if route == "refuse":
            st.markdown(f"""<div class="card refuse">
<div class="card-top">{chip("Declined by Supervisor", "redfill")}</div>
<h3>This request was not carried out</h3>
<p class="req">“{html.escape(state['request'])}”</p>
<p>The console cannot <b>{html.escape(state.get('feedback') or '')}</b>. The detectors and the number of alerts
are frozen after testing, true labels of test-period payments are hidden from every agent, and no agent can act
on a card.</p>
<p class="muted">No tool was called. The agent trail below shows the decision.</p></div>""",
                        unsafe_allow_html=True)
        elif status == "error":
            st.markdown(f'<div class="card refuse"><div class="card-top">{chip("Not found", "redfill")}</div>'
                        f'<p>{html.escape(state.get("draft") or "")}</p></div>', unsafe_allow_html=True)
        elif route == "clarify":
            st.markdown(f'<div class="card refuse"><div class="card-top">{chip("Needs input", "redfill")}</div>'
                        f'<p>{html.escape(state.get("draft") or "")}</p></div>', unsafe_allow_html=True)
        elif route == "queue":
            qq = state["queue"]
            st.markdown(f"""<div class="card">
<div class="card-top">{chip("Triage", "navy")}</div>
<h3>Today's queue</h3>
<p>{num(qq['n_in_window'])} of the {qq['k']} alerts fall in hours {h0}–{h1}. Tick a row in the table, or ask for
a payment id, to open an investigation.</p></div>""", unsafe_allow_html=True)

        v = state.get("votes")
        if v and status != "error":
            f = state["features"]
            if status == "passed":
                crit = chip("Critic passed", "green")
            elif status == "blocked":
                crit = chip("Critic blocked the draft", "redfill")
            else:
                crit = chip(status, "line")
            inq = chip("In today's queue", "navy") if v["rank"] <= card["k"] else chip("Outside the queue", "line")
            st.markdown(f"""<div class="card">
<div class="card-top">{inq}{crit}<span class="muted small">hour {v['hour']} · clock {v['clock_hour']}:00</span></div>
<h3 class="tx">Payment <span class="num">{v['tx_id']}</span></h3>
<div class="tiles">
  <div class="tile"><div class="kpi-l">Queue rank</div>{num(f"{v['rank']:,}")}<div class="muted small">score {v['score']:.4f}</div></div>
  <div class="tile"><div class="kpi-l">Amount</div>{num(f"€{v['amount_eur']:,.2f}")}</div>
  <div class="tile"><div class="kpi-l">Detectors reacting</div>{num(v['n_reacting'])}<span class="unit"> / 4</span></div>
</div></div>""", unsafe_allow_html=True)

            fig, ax = plt.subplots(1, 2, figsize=(7.2, 2.5), dpi=150)
            names = list(v["votes"]); pct = [v["votes"][d]["percentile"] for d in names]
            ax[0].barh(names[::-1], pct[::-1], color=[NAVY if v["votes"][d]["reacts"] else MIST for d in names[::-1]],
                       height=0.55)
            ax[0].axvline(1 - card["react_top_share"], color=RISE, ls=":", lw=0.9)
            ax[0].set_xlim(0, 1); ax[0].set_title("Detector percentile · navy = reacts (top 1%)", fontsize=7.5,
                                                  color=MUTE, loc="left")
            fz = f["features"]
            ax[1].barh([u["feature"] for u in fz][::-1], [u["z"] for u in fz][::-1],
                       color=[RISE if u["z"] > 0 else BLUE for u in fz][::-1], height=0.55)
            ax[1].axvline(0, color=MUTE, lw=0.7)
            ax[1].set_title("Most unusual features · z against training", fontsize=7.5, color=MUTE, loc="left")
            for a in ax:
                a.tick_params(labelsize=7, colors="#5B6475")
                for sp in ("top", "right"):
                    a.spines[sp].set_visible(False)
                for sp in ("left", "bottom"):
                    a.spines[sp].set_color("#D5DCE6")
                a.set_facecolor("none")
            fig.patch.set_alpha(0); fig.tight_layout()
            st.pyplot(fig, width="stretch")

            if state.get("draft"):
                st.markdown(f"""<div class="card"><div class="card-top">{chip("Case-writer", "navy")}
<span class="muted small">{"template wording (demo mode)" if DEMO else "worded by Claude from tool facts"}</span></div>
<h3>Draft case memo</h3><pre class="draft">{html.escape(state['draft'])}</pre></div>""",
                            unsafe_allow_html=True)

            if status == "passed":
                st.markdown('<div class="approve-h">Investigator decision · nothing happens to the card until you '
                            'press a button · the detectors stay frozen</div>', unsafe_allow_html=True)
                b1, b2 = st.columns(2)
                key = str(v["tx_id"])
                b1.button("Confirm fraud and block card (approve)", type="primary", width="stretch", key="ap" + key,
                          on_click=_decide, args=(v["tx_id"], "Blocked"))
                b2.button("Dismiss alert", width="stretch", key="dm" + key, on_click=_decide,
                          args=(v["tx_id"], "Dismissed"))
                last = next((x for x in ss.decisions if x[1] == v["tx_id"]), None)
                if last:
                    st.markdown(f'<div class="toast"><span class="dot"></span>Payment {last[1]} '
                                f'<b>{last[2].lower()}</b> by the investigator at {last[0]}. '
                                f'Logged for this session only.</div>', unsafe_allow_html=True)

        n_tr = len(state.get("trail", []))
        with st.expander(f"Agent trail · {n_tr} step{'s' if n_tr != 1 else ''} (every agent, tool call and output)",
                         expanded=(route == "refuse")):
            for i, e in enumerate(state.get("trail", []), 1):
                st.markdown(f'<div class="trail"><span class="trail-n">{i}</span><b>{e["agent"]}</b>'
                            f'<code>{html.escape(e["action"])}</code></div>', unsafe_allow_html=True)
                if isinstance(e["output"], (dict, list)):
                    st.json(e["output"], expanded=False)
                else:
                    st.markdown(f'<div class="trail-out">{html.escape(str(e["output"]))}</div>',
                                unsafe_allow_html=True)

if ss.decisions:
    st.markdown('<div class="sec-head" style="margin-top:28px"><h2>Investigator decisions this session</h2></div>',
                unsafe_allow_html=True)
    st.dataframe(pd.DataFrame(ss.decisions, columns=["Time", "Payment", "Decision"]), hide_index=True,
                 width="stretch", column_config={"Payment": st.column_config.NumberColumn(format="%d")})

st.markdown(f'<div class="foot">Every number on this page comes from a Python tool in app/tools.py. '
            f'A detector reacts when the payment is in its top {card["react_top_share"]:.0%} of the test period. '
            f'V1–V28 are anonymised PCA components.</div>', unsafe_allow_html=True)
