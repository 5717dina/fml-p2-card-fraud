"""Visual theme for the console: colours, type and components from the user's design board
(navy/blue/sky palette, Pretendard, white cards, board-style tables, chips)."""
NAVY, BLUE, BLUE_D = "#123274", "#275DA7", "#1E4C8F"
INK, SUB, MUTE, MIST = "#1A2233", "#5B6475", "#6B7486", "#B0BBC1"
RISE, GREEN, GOLD = "#D7343C", "#1F7A4D", "#F1C142"

CSS = """
<link rel="stylesheet" href="https://cdn.jsdelivr.net/gh/orioncactus/pretendard@v1.3.9/dist/web/variable/pretendardvariable.min.css">
<style>
:root{--navy:#123274;--blue:#275DA7;--blue-d:#1E4C8F;--ink:#1A2233;--sub:#5B6475;--mute:#6B7486;--mist:#B0BBC1;
--line:#E2E7EF;--line2:#CDD5E1;--board:#EDF0F4;--alt:#F4F7FB;--sky0:#F6F9FD;--sky1:#EDF3FB;--sky2:#DCE8F7;--sky3:#BBD0EE;
--rise:#D7343C;--red:#C8102E;--green:#1F7A4D;--gold:#F1C142;--gold-d:#B8860B;
--sh:0 1px 2px rgba(18,40,90,.05),0 8px 24px -8px rgba(18,40,90,.14);
--f:"Pretendard Variable",Pretendard,"Noto Sans KR",system-ui,-apple-system,sans-serif}
html,body,[class*="css"],.stApp,.stMarkdown,button,input,select,textarea{font-family:var(--f)!important;letter-spacing:-.01em}
.stApp{background:var(--board);color:var(--ink)}
header[data-testid="stHeader"]{background:transparent;height:0}
[data-testid="stToolbar"],[data-testid="stSidebarCollapsedControl"]{display:none}
.block-container{padding-top:0!important;max-width:1320px}
.num{font-variant-numeric:tabular-nums;font-weight:800;color:var(--navy)}
.unit{font-size:.8em;color:var(--sub);font-weight:600;margin-left:2px}
.muted{color:var(--mute)} .small{font-size:12.5px}
/* header */
.hdr{display:flex;align-items:center;justify-content:space-between;gap:12px;flex-wrap:wrap;background:#fff;
 margin:12px 0 0;padding:14px 28px;border-bottom:1px solid var(--line);border-radius:16px 16px 0 0}
.brand{display:flex;align-items:center;gap:10px}
.brand-sub{font-size:11px;color:var(--mute);line-height:1}
.brand-name{font-size:19px;font-weight:800;color:var(--navy);line-height:1.25}
.hdr-mode{display:flex;align-items:center;gap:8px;flex-wrap:wrap}
.hdr-note{font-size:12.5px;color:var(--mute)}
/* hero */
.hero{margin:0 0 22px;padding:30px 28px 20px;border-radius:0 0 16px 16px;box-shadow:var(--sh);background:linear-gradient(180deg,#fff 0%,var(--sky1) 100%);
 border-bottom:1px solid var(--line);display:grid;grid-template-columns:1.1fr 1fr;gap:28px;align-items:center}
.hero h1{font-size:34px!important;font-weight:800!important;color:var(--navy)!important;line-height:1.22!important;padding:0!important;margin:0 0 10px!important}
.hero p{color:var(--sub);font-size:15.5px;line-height:1.6;margin:0}
.kpis{display:grid;grid-template-columns:1fr 1fr;gap:10px}
.kpi{background:#fff;border-radius:14px;box-shadow:var(--sh);padding:12px 16px}
.kpi .num{font-size:28px}
.kpi-l{font-size:12px;color:var(--mute);margin-bottom:2px}
.fall{color:var(--rise);font-size:13px;font-weight:700;margin-left:6px}
.hero-foot{grid-column:1/-1;font-size:12.5px;color:var(--mute)}
/* chips */
.chip{display:inline-block;font-size:12px;font-weight:700;padding:3px 9px;border-radius:4px;margin-right:6px;
 line-height:1.4;white-space:nowrap;vertical-align:middle}
.chip-line{border:1px solid var(--line2);color:var(--slate,#44515C);background:#fff}
.chip-navy{background:var(--navy);color:#fff}
.chip-red{border:1px solid var(--rise);color:var(--rise);background:#fff}
.chip-redfill{background:var(--rise);color:#fff}
.chip-green{border:1px solid var(--green);color:var(--green);background:#fff}
.chip-gold{border:1px dashed var(--gold-d);color:var(--gold-d);background:#FFF9E6}
/* sections & cards */
.sec-head{display:flex;align-items:center;gap:10px;flex-wrap:wrap;margin-top:6px}
.sec-head h2{font-size:22px!important;font-weight:800!important;color:var(--ink)!important;padding:0!important;margin:0!important}
.sec-sub{color:var(--sub);font-size:14px;margin:6px 0 10px}
.scen-label{font-size:12.5px;color:var(--mute);font-weight:700;margin:6px 0 10px}
.card{background:#fff;border-radius:14px;box-shadow:var(--sh);padding:18px 20px;margin-bottom:14px}
.card h3{font-size:19px!important;font-weight:800!important;color:var(--ink)!important;padding:6px 0 6px!important;margin:0!important}
.card p{color:var(--sub);font-size:14.5px;line-height:1.6;margin:6px 0}
.card-top{display:flex;align-items:center;gap:4px;flex-wrap:wrap}
.card.mv{font-size:14.5px;color:var(--sub);line-height:1.9;padding:14px 18px}
.card.mv .num{font-size:16px}
.card.empty{background:var(--sky0);box-shadow:none;border:1px dashed var(--sky3);text-align:center;padding:40px 20px}
.card.refuse{border-left:4px solid var(--rise)}
.card .req{font-weight:700;color:var(--ink);background:var(--alt);border-radius:8px;padding:8px 12px}
.tx .num{font-size:inherit}
.tiles{display:grid;grid-template-columns:repeat(3,1fr);gap:10px;margin-top:8px}
.tile{background:var(--sky0);border:1px solid var(--line);border-radius:10px;padding:10px 12px}
.tile .num{font-size:26px}
pre.draft{white-space:pre-wrap;font-family:var(--f)!important;font-size:14px;line-height:1.65;color:var(--ink);
 background:var(--alt);border-radius:10px;padding:14px 16px;margin:6px 0 0;border:0}
.approve-h{font-size:12.5px;color:var(--mute);font-weight:700;margin:4px 0 6px}
.toast{background:var(--navy);color:#fff;border-radius:10px;padding:12px 16px;font-size:14px;margin:8px 0 12px;box-shadow:var(--sh)}
.toast b{color:var(--gold)} .toast .dot{display:inline-block;width:9px;height:9px;border-radius:50%;background:var(--gold);margin-right:9px}
.trail{display:flex;align-items:center;gap:8px;margin:10px 0 2px;font-size:14px;color:var(--ink)}
.trail-n{width:20px;height:20px;border-radius:50%;background:var(--navy);color:#fff;font-size:11px;font-weight:800;
 display:inline-flex;align-items:center;justify-content:center;flex:none}
.trail code{background:var(--sky1);color:var(--blue-d);border-radius:4px;padding:1px 6px;font-size:12.5px}
.trail-out{color:var(--sub);font-size:13.5px;margin-left:28px}
.foot{color:var(--mute);font-size:12px;border-top:1px solid var(--line2);margin-top:28px;padding:14px 0 30px}
/* streamlit widgets */
[data-testid="stDataFrame"]{border-top:2px solid var(--ink);border-radius:0;background:#fff}
div[data-testid="stExpander"] details{background:#fff;border:1px solid var(--line);border-radius:12px}
.stButton>button{border-radius:8px;font-weight:700;min-height:42px}
.stButton>button[kind="primary"]{background:var(--navy);border-color:var(--navy)}
.stButton>button[kind="primary"]:hover{background:var(--blue-d);border-color:var(--blue-d)}
.stButton>button[kind="secondary"]{background:#fff;border:1px solid var(--line2);color:var(--ink);font-weight:600}
.stButton>button[kind="secondary"]:hover{border-color:var(--blue);color:var(--blue)}
.stTextInput input,.stSelectbox div[data-baseweb="select"]>div{border-radius:8px;background:#fff}
label p{font-weight:700!important;color:var(--ink)!important}
/* phone */
@media (max-width:760px){
 .hdr,.hero{padding-left:16px;padding-right:16px}
 .hero{grid-template-columns:1fr;padding-top:20px;gap:16px}
 .hero h1{font-size:24px!important}
 .hero p{font-size:14px}
 .kpi .num{font-size:22px}
 .hdr-note{display:none}
 .brand-name{font-size:16px}
 .tile .num{font-size:20px}
 .sec-head h2{font-size:19px!important}
}
</style>
"""
