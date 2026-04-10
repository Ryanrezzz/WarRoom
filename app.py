"""War Room Dashboard — Streamlit UI for visualizing the war room decision.

Run with: streamlit run app.py
"""

import json
import os
import sys
import streamlit as st
import pandas as pd

# Page config
st.set_page_config(
    page_title="War Room — Launch Decision",
    page_icon="🚨",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom CSS
st.markdown("""
<style>
    .main-header {
        font-size: 2.4rem;
        font-weight: 700;
        background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
        margin-bottom: 0;
    }
    .decision-box {
        padding: 2rem;
        border-radius: 16px;
        text-align: center;
        margin: 1rem 0;
    }
    .roll-back { background: linear-gradient(135deg, #ff6b6b 0%, #ee5a24 100%); color: white; }
    .pause { background: linear-gradient(135deg, #f9ca24 0%, #f0932b 100%); color: #333; }
    .proceed { background: linear-gradient(135deg, #6ab04c 0%, #38ada9 100%); color: white; }
    .metric-card {
        background: #1e1e2e;
        border-radius: 12px;
        padding: 1rem;
        border-left: 4px solid;
        margin: 0.5rem 0;
    }
    .metric-pass { border-color: #6ab04c; }
    .metric-fail { border-color: #ff6b6b; }
    .risk-high { background: #ff6b6b22; border-left: 4px solid #ff6b6b; }
    .risk-medium { background: #f9ca2422; border-left: 4px solid #f9ca24; }
    .risk-low { background: #6ab04c22; border-left: 4px solid #6ab04c; }
    .agent-trace { 
        font-family: 'Courier New', monospace;
        background: #0d1117;
        color: #58a6ff;
        padding: 1rem;
        border-radius: 8px;
        font-size: 0.85rem;
    }
    .stMetric > div { background: #1e1e2e; padding: 1rem; border-radius: 12px; }
</style>
""", unsafe_allow_html=True)


def load_output():
    """Load the final decision JSON."""
    output_path = os.path.join(os.path.dirname(__file__), "output", "final_decision.json")
    if not os.path.exists(output_path):
        return None
    with open(output_path) as f:
        return json.load(f)


def load_metrics():
    """Load the metrics data."""
    data_path = os.path.join(os.path.dirname(__file__), "data", "metrics.json")
    with open(data_path) as f:
        return json.load(f)


def load_feedback():
    """Load the feedback data."""
    data_path = os.path.join(os.path.dirname(__file__), "data", "feedback.json")
    with open(data_path) as f:
        return json.load(f)


def load_trace_log():
    """Load the run trace log."""
    log_path = os.path.join(os.path.dirname(__file__), "output", "run_trace.log")
    if os.path.exists(log_path):
        with open(log_path) as f:
            return f.read()
    return "No trace log found. Run `python main.py` first."


def run_pipeline():
    """Run the war room pipeline."""
    import subprocess
    env_path = os.path.join(os.path.dirname(__file__), ".env")
    
    with st.spinner("🚀 Running War Room agents... This takes about 7 seconds."):
        result = subprocess.run(
            [sys.executable, "main.py"],
            cwd=os.path.dirname(__file__) or ".",
            capture_output=True,
            text=True,
            timeout=60
        )
    
    if result.returncode == 0:
        st.success("✅ Pipeline completed successfully!")
        return True
    else:
        st.error(f"❌ Pipeline failed:\n{result.stderr}")
        return False


# ── Sidebar ──
with st.sidebar:
    st.markdown("### ⚙️ Controls")
    
    if st.button("🚀 Run War Room Pipeline", use_container_width=True, type="primary"):
        if run_pipeline():
            st.rerun()
    
    st.markdown("---")
    st.markdown("### 📂 Data Files")
    st.markdown("- `data/metrics.json` — 10-day metrics")
    st.markdown("- `data/feedback.json` — 30 feedback entries")
    st.markdown("- `data/release_notes.md` — Release info")
    
    st.markdown("---")
    st.markdown("### 🏗️ Agent Pipeline")
    st.code("START\n  → PM Agent\n  → Data Analyst\n  → Marketing Agent\n  → Risk Agent\n  → Orchestrator\nEND", language=None)


# ── Main Content ──
st.markdown('<h1 class="main-header">🚨 War Room — Launch Decision Dashboard</h1>', unsafe_allow_html=True)
st.caption("Multi-Agent Decision System for Smart Checkout Flow v2")

data = load_output()

if data is None:
    st.warning("⚠️ No output found. Click **Run War Room Pipeline** in the sidebar to generate the decision.")
    st.stop()

# ── Decision Banner ──
decision = data["decision"]
confidence = data["confidence_score"]

decision_class = {
    "Roll Back": "roll-back",
    "Pause": "pause",
    "Proceed": "proceed"
}.get(decision, "pause")

st.markdown(f"""
<div class="decision-box {decision_class}">
    <h1 style="margin:0; font-size:3rem;">{'🔴' if decision == 'Roll Back' else '🟡' if decision == 'Pause' else '🟢'} {decision.upper()}</h1>
    <h3 style="margin:0.5rem 0 0 0; opacity:0.9;">Confidence: {confidence}</h3>
</div>
""", unsafe_allow_html=True)

# ── Key Metrics Row ──
st.markdown("---")
trace = data.get("agent_trace", {})

col1, col2, col3, col4, col5 = st.columns(5)
with col1:
    st.metric("PM Lean", trace.get("pm_lean", "—"))
with col2:
    st.metric("Risk Recommendation", trace.get("risk_recommendation", "—"))
with col3:
    st.metric("Metrics Failing", f"{trace.get('metrics_failing', 0)} / 6")
with col4:
    st.metric("Anomalies Detected", trace.get("anomalies_detected", 0))
with col5:
    risk_emoji = {"HIGH": "🔴", "MEDIUM": "🟡", "LOW": "🟢"}.get(trace.get("perception_risk", ""), "")
    st.metric("Perception Risk", f"{risk_emoji} {trace.get('perception_risk', '—')}")


# ── Tabs ──
tab1, tab2, tab3, tab4, tab5, tab6 = st.tabs([
    "📊 Rationale", "⚠️ Risk Register", "📋 Action Plan", 
    "💬 Communications", "📈 Metrics Timeline", "🔍 Trace Log"
])

# ── Tab 1: Rationale ──
with tab1:
    st.subheader("Decision Rationale")
    st.write(data["rationale"]["summary"])
    
    st.subheader("Key Drivers")
    for driver in data["rationale"]["key_drivers"]:
        st.markdown(f"- 📌 {driver}")
    
    st.subheader("Feedback Summary")
    st.info(data["rationale"]["feedback_summary"])
    
    st.subheader("What Would Increase Confidence?")
    st.write(data["confidence_improvement"])

# ── Tab 2: Risk Register ──
with tab2:
    st.subheader("Risk Register")
    for i, risk in enumerate(data.get("risk_register", []), 1):
        severity = risk["severity"]
        emoji = {"HIGH": "🔴", "MEDIUM": "🟡", "LOW": "🟢"}.get(severity, "⚪")
        css_class = f"risk-{severity.lower()}"
        
        with st.container():
            st.markdown(f"""
            <div class="metric-card {css_class}" style="padding: 1rem; border-radius: 8px; margin-bottom: 0.75rem;">
                <strong>{emoji} Risk {i} — {severity}</strong><br>
                {risk['risk']}<br><br>
                <em>Mitigation:</em> {risk['mitigation']}
            </div>
            """, unsafe_allow_html=True)

# ── Tab 3: Action Plan ──
with tab3:
    st.subheader("Action Plan (24-48 Hours)")
    
    action_df = pd.DataFrame(data.get("action_plan", []))
    if not action_df.empty:
        action_df.columns = ["Action", "Owner", "Deadline"]
        action_df.index = range(1, len(action_df) + 1)
        st.table(action_df)

# ── Tab 4: Communications ──
with tab4:
    col_a, col_b = st.columns(2)
    
    with col_a:
        st.subheader("📢 Internal Slack Message")
        st.text_area(
            "Copy this for Slack:",
            data.get("communication_plan", {}).get("internal", "N/A"),
            height=200,
            key="internal_msg"
        )
    
    with col_b:
        st.subheader("📧 External Customer Message")
        st.text_area(
            "Copy this for customers:",
            data.get("communication_plan", {}).get("external", "N/A"),
            height=200,
            key="external_msg"
        )

# ── Tab 5: Metrics Timeline ──
with tab5:
    st.subheader("10-Day Metrics Timeline")
    
    metrics_data = load_metrics()
    df = pd.DataFrame(metrics_data["days"])
    df = df.set_index("day")
    
    metric_options = [
        "activation_conversion", "dau_wau_ratio", "d1_retention",
        "crash_rate", "api_latency_p95", "payment_success_rate",
        "support_ticket_volume", "feature_adoption_funnel"
    ]
    
    selected = st.multiselect(
        "Select metrics to plot:",
        metric_options,
        default=["crash_rate", "payment_success_rate", "api_latency_p95"]
    )
    
    if selected:
        st.line_chart(df[selected])
    
    st.subheader("Raw Data")
    st.dataframe(df, use_container_width=True)

# ── Tab 6: Trace Log ──
with tab6:
    st.subheader("Execution Trace Log")
    trace_log = load_trace_log()
    st.markdown(f'<div class="agent-trace">{trace_log.replace(chr(10), "<br>")}</div>', unsafe_allow_html=True)
    
    st.subheader("Full JSON Output")
    st.json(data)
