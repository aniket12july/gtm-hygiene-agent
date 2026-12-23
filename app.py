from __future__ import annotations

import os
import sqlite3
import tempfile
from contextlib import closing
from pathlib import Path

import pandas as pd
import streamlit as st

from gtm import charts
from gtm.enrich import get_enricher
from gtm.pipeline import run

st.set_page_config(
    page_title="SignalOps — GTM Intelligence",
    page_icon="◈",
    layout="wide",
    initial_sidebar_state="expanded",
)

# A restrained, dark editorial interface inspired by the motion and depth of the
# supplied references. CSS-only motion keeps the app lightweight and reliable.
st.markdown(
    """
    <style>
    @import url('https://fonts.googleapis.com/css2?family=DM+Mono:wght@400;500&family=Manrope:wght@400;500;600;700;800&family=Material+Symbols+Rounded&display=swap');
    :root { --ink:#f2f3ef; --muted:#929a9b; --line:rgba(220,235,230,.11); --panel:#121a1b; --panel2:#172122; --lime:#c9f36a; --mint:#72e0c0; }
    html { scroll-behavior:smooth; }
    .stApp { background: radial-gradient(ellipse at 82% 2%, rgba(46,112,91,.22), transparent 32%), radial-gradient(ellipse at 6% 30%, rgba(97,120,54,.11), transparent 35%), #0a1011; color:var(--ink); font-family:'Manrope',sans-serif; }
    [data-testid="stHeader"] { background:rgba(10,16,17,.78); backdrop-filter:blur(18px); }
    [data-testid="stSidebar"] { background:#0d1516; border-right:1px solid var(--line); }
    [data-testid="stSidebar"] * { font-family:'Manrope',sans-serif; }
    .block-container { max-width:1440px; padding-top:4.5rem; padding-bottom:4rem; }
    /* Let Streamlit's icon elements keep their own ligature fonts.
       The previous global span/div font rule rendered icon names as text. */
    .stApp, .stApp h1, .stApp h2, .stApp h3, .stApp p, .stApp label, .stApp input, .stApp button { font-family:'Manrope',sans-serif; }
    span.material-icons, span.material-icons-round, span.material-symbols-rounded,
    [data-testid='stIconMaterial'], [data-testid='stExpanderToggleIcon'] {
        font-family:'Material Symbols Rounded','Material Icons',sans-serif !important;
        font-weight:normal !important;
        font-style:normal !important;
        letter-spacing:normal !important;
        text-transform:none !important;
        white-space:nowrap !important;
        word-wrap:normal !important;
        direction:ltr !important;
        -webkit-font-feature-settings:'liga';
        font-feature-settings:'liga';
    }
    /* Keep the Advanced settings expander label and chevron aligned. */
    [data-testid='stExpander'] summary { display:flex; align-items:center; gap:.5rem; }
    [data-testid='stExpander'] summary p { margin:0 !important; }
    .mono { font-family:'DM Mono',monospace; letter-spacing:.08em; text-transform:uppercase; }
    .eyebrow { color:var(--lime); font:500 10px 'DM Mono',monospace; letter-spacing:.18em; text-transform:uppercase; }
    .hero { position:relative; overflow:hidden; display:grid; grid-template-columns:minmax(0,1.15fr) minmax(0,1fr); gap:40px; align-items:center; border:1px solid var(--line); border-radius:20px; padding:26px 34px; background:linear-gradient(118deg,rgba(25,42,40,.97),rgba(15,25,26,.91) 62%,rgba(25,39,32,.88)); box-shadow:0 24px 90px rgba(0,0,0,.22); animation:rise .75s ease both; }
    .hero:before { content:''; position:absolute; width:430px;height:430px;right:-100px;top:-250px;border-radius:50%;border:1px solid rgba(201,243,106,.2);box-shadow:0 0 0 42px rgba(201,243,106,.025),0 0 0 90px rgba(201,243,106,.02); }
    .hero:after { content:'';position:absolute;inset:0;pointer-events:none;background:linear-gradient(115deg,transparent 35%,rgba(255,255,255,.025),transparent 68%);transform:translateX(-100%);animation:sweep 8s ease-in-out infinite; }
    .hero h1 { color:#f4f5ee; font-size:clamp(2rem,3.4vw,3.1rem);line-height:1.08;letter-spacing:-.06em;font-weight:800;margin:.5rem 0 .7rem;padding:0; }
    .hero h1 em { color:var(--lime);font-style:normal; }
    .hero p { color:#aab5b0;max-width:560px;font-size:13px;line-height:1.7;margin:0; }
    .steps { position:relative;z-index:1;display:grid;grid-template-columns:1fr 1fr;gap:10px; }
    .step { background:rgba(10,18,18,.62);border:1px solid var(--line);border-radius:12px;padding:13px 15px; }
    .step span { color:var(--lime);font:10px 'DM Mono',monospace;letter-spacing:.12em; }
    .step b { display:block;color:#edf2eb;font-size:13px;margin:4px 0 3px; }
    .step small { display:block;color:#8d9a97;font-size:11px;line-height:1.55; }
    .section-head { display:flex;align-items:end;justify-content:space-between;margin:34px 0 14px;gap:12px; }
    .section-head h2 { color:#f0f3ed;font-size:19px;letter-spacing:-.04em;margin:4px 0 0;font-weight:700; }
    .section-note { color:var(--muted);font-size:11px; }
    .metric-card { background:linear-gradient(145deg,#172222,#11191a);border:1px solid var(--line);border-radius:16px;padding:19px 20px;min-height:126px;animation:rise .65s ease both; }
    .metric-label { color:#8d9a97;font:10px 'DM Mono',monospace;text-transform:uppercase;letter-spacing:.12em; }
    .metric-value { color:#f3f5ef;font-size:32px;font-weight:700;letter-spacing:-.07em;margin-top:10px;line-height:1; }
    .metric-foot { color:#81918c;font-size:11px;margin-top:10px; }
    .panel { background:rgba(18,27,28,.9);border:1px solid var(--line);border-radius:17px;padding:20px 22px; }
    .panel-title { color:#edf2eb;font-size:14px;font-weight:700;margin-bottom:4px; }
    .panel-sub { color:#82908c;font-size:11px;margin-bottom:16px; }
    .pill { display:inline-block;border:1px solid rgba(201,243,106,.22);border-radius:99px;padding:5px 9px;color:var(--lime);font:9px 'DM Mono',monospace;text-transform:uppercase;letter-spacing:.1em; }
    .status-dot { display:inline-block;width:7px;height:7px;background:var(--lime);border-radius:50%;box-shadow:0 0 12px rgba(201,243,106,.7);margin-right:8px; }
    div[data-testid="stButton"] button { background:var(--lime);color:#111812;border:0;border-radius:10px;font-weight:800;letter-spacing:-.02em;padding:.72rem 1.15rem;transition:transform .2s ease,box-shadow .2s ease; }
    div[data-testid="stButton"] button:hover { background:#d9ff82;color:#111812;transform:translateY(-2px);box-shadow:0 9px 28px rgba(201,243,106,.16); }
    div[data-testid="stDownloadButton"] button { background:#1c2928;color:#e9f0e9;border:1px solid var(--line);border-radius:9px; }
    div[data-testid="stDownloadButton"] button:hover { border-color:var(--lime);color:var(--lime); }
    div[data-testid="stTextInput"] input, div[data-testid="stSelectbox"] div[data-baseweb="select"] { background:#111a1b;color:#eef3ed;border-color:#293737;border-radius:9px; }
    div[data-testid="stFileUploader"] section { background:#111a1b;border:1px dashed #3a5149;border-radius:12px; }
    div[data-testid="stDataFrame"] { border:1px solid var(--line);border-radius:12px;overflow:hidden; }
    .stTabs [data-baseweb="tab-list"] { gap:7px;background:transparent; }
    .stTabs [data-baseweb="tab"] { background:#111a1b;border:1px solid var(--line);border-radius:8px;color:#9ba8a2;padding:8px 15px; }
    .stTabs [aria-selected="true"] { background:#20302b!important;color:var(--lime)!important;border-color:rgba(201,243,106,.3)!important; }
    .sidebar-brand { display:flex;align-items:center;gap:10px;padding:8px 0 25px; }
    .brand-mark { width:34px;height:34px;border-radius:10px;background:var(--lime);color:#111812;display:grid;place-items:center;font-size:19px;font-weight:800; }
    .brand-name { color:#f0f4ed;font-size:14px;font-weight:800;letter-spacing:-.04em; }
    .brand-caption { color:#788783;font:9px 'DM Mono',monospace;letter-spacing:.12em;text-transform:uppercase;margin-top:2px; }
    .sidebar-label { color:#71817c;font:9px 'DM Mono',monospace;text-transform:uppercase;letter-spacing:.16em;margin:20px 0 8px; }
    .sidebar-foot { color:#71817c;font-size:10px;line-height:1.7;border-top:1px solid var(--line);padding-top:16px;margin-top:26px; }
    .empty { text-align:center;padding:36px 18px;color:#84918d;background:#111a1b;border:1px dashed #344541;border-radius:14px; }
    .empty strong { display:block;color:#e6eee5;font-size:15px;margin:8px 0; }
    @keyframes rise { from{opacity:0;transform:translateY(13px)}to{opacity:1;transform:translateY(0)} }
    @keyframes sweep { 0%,65%{transform:translateX(-110%)}100%{transform:translateX(110%)} }
    @media(max-width:900px){.hero{grid-template-columns:1fr;gap:20px;padding:24px 22px}}
    @media(max-width:560px){.steps{grid-template-columns:1fr}}
    @media(max-width:700px){.metric-value{font-size:27px}}
    </style>
    """,
    unsafe_allow_html=True,
)


# Copy the Supabase secrets into the environment, where gtm/cloud_cache.py reads them.
try:
    for _name in ("SUPABASE_URL", "SUPABASE_KEY"):
        if _name in st.secrets:
            os.environ[_name] = st.secrets[_name]
except FileNotFoundError:
    pass  # no secrets file when running locally


def metric(label: str, value: str, foot: str) -> None:
    st.markdown(
        f'<div class="metric-card"><div class="metric-label">{label}</div>'
        f'<div class="metric-value">{value}</div><div class="metric-foot">{foot}</div></div>',
        unsafe_allow_html=True,
    )


def section(label: str, title: str, note: str = "") -> None:
    st.markdown(
        f'<div class="section-head"><div><div class="eyebrow">{label}</div>'
        f'<h2>{title}</h2></div><div class="section-note">{note}</div></div>',
        unsafe_allow_html=True,
    )


def read_table(db_path: Path, query: str) -> pd.DataFrame:
    # sqlite3.Connection is a transaction context manager, not a resource
    # closing context manager. Explicitly close it before TemporaryDirectory
    # cleanup, otherwise Windows can keep gtm.db locked (WinError 32).
    with closing(sqlite3.connect(db_path)) as con:
        return pd.read_sql_query(query, con)


with st.sidebar:
    st.markdown(
        '<div class="sidebar-brand"><div class="brand-mark">◈</div><div>'
        '<div class="brand-name">SIGNALOPS</div><div class="brand-caption">GTM intelligence</div></div></div>',
        unsafe_allow_html=True,
    )
    st.markdown('<div class="sidebar-label">Workspace</div>', unsafe_allow_html=True)
    st.markdown("<span class='status-dot'></span> Pipeline studio", unsafe_allow_html=True)
    st.markdown('<div class="sidebar-label">Configuration</div>', unsafe_allow_html=True)
    mode = st.selectbox("Enrichment engine", ["Gemini AI", "Offline demo"], label_visibility="collapsed")
    use_gemini = mode == "Gemini AI"
    api_key = st.text_input("Gemini API key", type="password", placeholder="Paste key for this session", help="Your key is kept in this running app session and is not written to project files.") if use_gemini else ""
    model = st.text_input("Gemini model", value=os.environ.get("GEMINI_MODEL", "gemini-3.5-flash-lite")) if use_gemini else ""
    with st.expander("Advanced settings"):
        refresh_cache = st.toggle("Refresh cached Gemini enrichments", value=False, help="Ignore saved results and ask Gemini again for every account in this run.")
        delay = st.number_input("Delay between Gemini requests (seconds)", min_value=0.0, max_value=30.0, value=6.0, step=1.0)
        top_n = st.slider("Top accounts per owner", min_value=3, max_value=15, value=5)
    st.markdown('<div class="sidebar-foot">DATA HANDLING<br>Files are processed on the app server. Gemini mode sends company fields to Google and saves company names and results in Supabase.</div>', unsafe_allow_html=True)

st.markdown(
    '<div class="hero"><div><div class="eyebrow">◈ &nbsp; Revenue operations / intelligence layer</div>'
    '<h1>Clean data.<br><em>Clear pipeline.</em></h1>'
    '<p>A focused command center for healthier CRM data. Find duplicate accounts, enrich company profiles, surface deal risks and give every owner a sharper next move.</p></div>'
    '<div class="steps">'
    '<div class="step"><span>01</span><b>Deduplicate</b><small>Strong matches merge automatically. Uncertain pairs go to review.</small></div>'
    '<div class="step"><span>02</span><b>Enrich</b><small>Industry, headcount and parent company. Low confidence is not trusted.</small></div>'
    '<div class="step"><span>03</span><b>Score</b><small>Every account point comes with a readable reason.</small></div>'
    '<div class="step"><span>04</span><b>Prioritize</b><small>Flags stale deals, missing next steps, amounts and past close dates.</small></div>'
    '</div></div>',
    unsafe_allow_html=True,
)

section("01 / data source", "Bring your CRM into focus", "CSV input · local processing")
left, right = st.columns([1.1, 1], gap="large")
with left:
    st.markdown('<div class="panel"><div class="panel-title">Upload CRM exports</div><div class="panel-sub">Provide account and deal exports with the expected column headers.</div>', unsafe_allow_html=True)
    accounts_file = st.file_uploader("Accounts CSV", type=["csv"], key="accounts")
    deals_file = st.file_uploader("Deals CSV", type=["csv"], key="deals")
    st.markdown('</div>', unsafe_allow_html=True)
with right:
    st.markdown('<div class="panel"><div class="panel-title">Or explore with sample data</div><div class="panel-sub">Start with the included synthetic CRM dataset. No credentials are needed in offline mode.</div>', unsafe_allow_html=True)
    st.markdown('<div class="pill">76 accounts · 40 deals · synthetic</div><br><br>', unsafe_allow_html=True)
    use_sample = st.toggle("Use included sample dataset", value=not (accounts_file or deals_file))
    st.markdown('</div>', unsafe_allow_html=True)

if accounts_file and deals_file:
    source_label = "Uploaded CRM exports"
elif use_sample and not accounts_file and not deals_file:
    source_label = "Included synthetic dataset"
else:
    source_label = "Select both CSV files or enable sample data"

run_col, info_col = st.columns([1, 2], vertical_alignment="center")
with run_col:
    run_clicked = st.button("Run hygiene audit  ↗", type="primary", use_container_width=True)
with info_col:
    st.markdown(f'<span class="section-note"><span class="status-dot"></span>{source_label}</span>', unsafe_allow_html=True)

if run_clicked:
    if bool(accounts_file) != bool(deals_file):
        st.error("Please upload both accounts.csv and deals.csv, or use the included sample dataset.")
    elif not (use_sample and not accounts_file and not deals_file) and not (accounts_file and deals_file):
        st.error("Choose a data source before starting the audit.")
    elif use_gemini and not api_key.strip():
        st.error("Add your Gemini API key in the sidebar, or switch to Offline demo.")
    else:
        try:
            with tempfile.TemporaryDirectory(prefix="signalops-") as tmp:
                root = Path(tmp)
                data_dir, out_dir = root / "data", root / "out"
                data_dir.mkdir()
                if accounts_file and deals_file:
                    account_bytes, deal_bytes = accounts_file.getvalue(), deals_file.getvalue()
                else:
                    project_data = Path(__file__).parent / "data"
                    account_bytes = (project_data / "accounts.csv").read_bytes()
                    deal_bytes = (project_data / "deals.csv").read_bytes()
                (data_dir / "accounts.csv").write_bytes(account_bytes)
                (data_dir / "deals.csv").write_bytes(deal_bytes)

                accounts_df = pd.read_csv(data_dir / "accounts.csv")
                deals_df = pd.read_csv(data_dir / "deals.csv")
                required_accounts = {"account_id", "name", "domain", "country", "owner"}
                required_deals = {"deal_id", "account_id", "owner", "stage", "amount", "close_date", "last_activity", "next_step"}
                missing_a, missing_d = required_accounts - set(accounts_df.columns), required_deals - set(deals_df.columns)
                if missing_a or missing_d:
                    raise ValueError(f"Missing required columns — accounts: {sorted(missing_a)}; deals: {sorted(missing_d)}")
                if use_gemini:
                    os.environ["GEMINI_API_KEY"] = api_key.strip()
                    os.environ["GEMINI_MODEL"] = model.strip() or "gemini-3.5-flash-lite"
                    os.environ["GEMINI_DELAY_SECONDS"] = str(delay)
                    enricher_kind = "gemini"
                else:
                    enricher_kind = "mock"
                with st.spinner("Auditing accounts, checking duplicates and preparing owner insights…"):
                    cache_file = Path.home() / ".gtm-hygiene-agent" / "enrichment_cache.sqlite3"
                    summary, result = run(
                        data_dir, out_dir, get_enricher(enricher_kind), top_n=top_n,
                        cache_path=cache_file, refresh_cache=refresh_cache,
                    )
                db_path, report_path = out_dir / "gtm.db", out_dir / "report.html"
                scores_df = read_table(db_path, "SELECT s.account_id, a.name, s.owner, s.points, s.reasons FROM scores s LEFT JOIN accounts a ON a.account_id=s.account_id ORDER BY s.points DESC")
                flags_df = read_table(db_path, "SELECT f.deal_id, a.name AS account, f.owner, f.kind AS issue, f.severity, f.action, f.amount FROM deal_flags f LEFT JOIN accounts a ON a.account_id=f.account_id ORDER BY f.severity, f.owner")
                review_df = read_table(db_path, "SELECT a.name AS account_a, b.name AS account_b, d.score, d.reason FROM dup_pairs d LEFT JOIN accounts a ON a.account_id=d.a LEFT JOIN accounts b ON b.account_id=d.b WHERE d.decision='review' ORDER BY d.score DESC")
                enrich_df = read_table(db_path, "SELECT a.name, e.industry, e.headcount_band, e.parent, e.confidence, e.reason FROM enrichment e LEFT JOIN accounts a ON a.account_id=e.account_id ORDER BY e.confidence")
                st.session_state["audit"] = {
                    "summary": summary, "scores": scores_df, "flags": flags_df,
                    "review": review_df, "enrich": enrich_df,
                    "report": report_path.read_bytes(), "db": db_path.read_bytes(),
                    "source": source_label,
                }
                st.session_state["scroll_to_results"] = st.session_state.get("scroll_to_results_count", 0) + 1
                st.session_state["scroll_to_results_count"] = st.session_state["scroll_to_results"]
                # Avoid retaining the key beyond the active run.
                os.environ.pop("GEMINI_API_KEY", None)
        except Exception as exc:
            os.environ.pop("GEMINI_API_KEY", None)
            st.exception(exc)

if "audit" not in st.session_state:
    section("02 / live workspace", "Your audit, at a glance", "Run an audit to populate the workspace")
    st.markdown('<div class="empty">◈<strong>Your intelligence workspace is ready.</strong>Upload two CRM exports or use the synthetic dataset, then run the hygiene audit to reveal account quality, enrichment and deal risks.</div>', unsafe_allow_html=True)
else:
    audit = st.session_state["audit"]
    s = audit["summary"]
    st.markdown('<div id="audit-overview" style="scroll-margin-top:72px"></div>', unsafe_allow_html=True)
    section("02 / audit overview", "A clearer view of your pipeline", f"Engine · {s['enricher']}   /   Source · {audit['source']}")
    if s.get("enricher") == "gemini":
        st.caption(
            f"Gemini cache: {s.get('cached_enrichments', 0)} reused · "
            f"{s.get('gemini_requests', s['enriched'])} API requests this run. "
            "Cached results are stored locally on this computer."
        )
    m = st.columns(5, gap="small")
    with m[0]: metric("Accounts scanned", str(s["accounts"]), "CRM records analysed")
    with m[1]: metric("Unique accounts", str(s["unique_accounts"]), f"{s['auto_merged_pairs']} duplicate pairs merged")
    with m[2]: metric("Review queue", str(s["review_pairs"]), "Potential duplicates for a human")
    with m[3]: metric("Trusted enrichments", str(s["trusted_enrichments"]), f"of {s['enriched']} accounts enriched")
    with m[4]: metric("Deal flags", str(s["open_deal_flags"]), "Items needing attention")

    section("03 / intelligence", "Explore the findings", "Prioritise · inspect · take action")
    tab1, tab2, tab3, tab4, tab5 = st.tabs(["Account scores", "Deal risks", "Duplicate review", "AI enrichment", "Charts"])
    with tab1:
        st.markdown('<div class="panel-title">Highest-priority accounts</div><div class="panel-sub">Scores are explainable; each row includes the reasons behind its points.</div>', unsafe_allow_html=True)
        st.dataframe(audit["scores"], use_container_width=True, hide_index=True, height=360)
    with tab2:
        st.markdown('<div class="panel-title">Deals that need attention</div><div class="panel-sub">Review stale activity, missing next steps, past close dates and missing amounts.</div>', unsafe_allow_html=True)
        if audit["flags"].empty:
            st.success("No deal risks were detected.")
        else:
            st.dataframe(audit["flags"], use_container_width=True, hide_index=True, height=360)
    with tab3:
        st.markdown('<div class="panel-title">Human review queue</div><div class="panel-sub">Possible duplicates that were not merged automatically.</div>', unsafe_allow_html=True)
        if audit["review"].empty:
            st.success("No possible duplicate pairs need review.")
        else:
            st.dataframe(audit["review"], use_container_width=True, hide_index=True, height=320)
    with tab4:
        st.markdown('<div class="panel-title">Company intelligence</div><div class="panel-sub">Low-confidence results are surfaced for review instead of being silently trusted.</div>', unsafe_allow_html=True)
        st.dataframe(audit["enrich"], use_container_width=True, hide_index=True, height=360)
    with tab5:
        flags, scores = audit["flags"], audit["scores"]
        if flags.empty:
            st.success("No deal risks to chart.")
        else:
            deals = charts.flagged_deals(flags)
            k1, k2, k3 = st.columns(3)
            k1.metric("Value in flagged deals", f"EUR {deals['value'].sum():,.0f}")
            k2.metric("Flagged deals", len(deals))
            k3.metric("With a high-severity flag", int((deals["level"] == "High").sum()))
            with st.container(border=True):
                st.markdown('<div class="panel-title">Flagged deal value by owner</div><div class="panel-sub">EUR, each deal counted once under its most severe flag.</div>', unsafe_allow_html=True)
                st.altair_chart(charts.exposure_by_owner(flags), use_container_width=True, theme=None)
        left_col, right_col = st.columns(2, gap="medium")
        if not flags.empty:
            with left_col, st.container(border=True):
                st.markdown('<div class="panel-title">Flags by issue</div><div class="panel-sub">One deal can have several.</div>', unsafe_allow_html=True)
                st.altair_chart(charts.issues(flags), use_container_width=True, theme=None)
        if not scores.empty:
            with right_col, st.container(border=True):
                st.markdown('<div class="panel-title">Top accounts by score</div><div class="panel-sub">Ten highest, in points.</div>', unsafe_allow_html=True)
                st.altair_chart(charts.top_accounts(scores), use_container_width=True, theme=None)

    section("04 / export", "Take your findings with you", "Portable outputs")
    d1, d2, d3 = st.columns([1, 1, 2])
    with d1:
        st.download_button("↓  Download HTML report", data=audit["report"], file_name="gtm-hygiene-report.html", mime="text/html", use_container_width=True)
    with d2:
        st.download_button("↓  Download SQLite DB", data=audit["db"], file_name="gtm-hygiene.db", mime="application/x-sqlite3", use_container_width=True)
    with d3:
        st.markdown('<div class="section-note" style="padding:10px 0">Reports are generated from this run. Keep customer exports private and review AI-suggested enrichments before acting on them.</div>', unsafe_allow_html=True)

# Jump to the results once after a successful run. This comes last so the page above and below is already drawn.
# The run number makes the script different each time, so the browser runs it again.
run_number = st.session_state.pop("scroll_to_results", None)
if run_number:
    st.html(
        f"<script>/* run {run_number} */ setTimeout(() => document.getElementById('audit-overview')"
        "?.scrollIntoView({behavior: 'smooth', block: 'start'}), 300);</script>",
        unsafe_allow_javascript=True,
    )

st.markdown('<div style="border-top:1px solid rgba(220,235,230,.1);margin-top:54px;padding-top:17px;display:flex;justify-content:space-between;gap:12px;color:#71817c;font:9px DM Mono,monospace;letter-spacing:.1em;text-transform:uppercase"><span>SIGNALOPS / GTM HYGIENE AGENT</span><span>Built for cleaner revenue data · v1.0</span></div>', unsafe_allow_html=True)
