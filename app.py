import streamlit as st
import pandas as pd
import altair as alt
import os, tempfile, json
from config import APP_TITLE
from orchestrator import app as langgraph_app
from ingestion import IngestionEngine

# --- 1. INITIALIZATION ---
st.set_page_config(page_title="Chartered Vectorial", layout="wide")

def get_score_color(score):
    try:
        s = int(score)
        if s >= 75: return "green"
        if s >= 50: return "orange"
        return "red"
    except: return "gray"

def get_quadrant(f, i):
    # Standard 2x2 Matrix Logic
    if f >= 50 and i >= 50:
        return "Quick Wins"      # High Feasibility, High Impact
    elif f < 50 and i >= 50:
        return "Strategic"       # Low Feasibility, High Impact
    elif f >= 50 and i < 50:
        return "Fill-ins"        # High Feasibility, Low Impact
    else:
        return "Low Priority"    # Low Feasibility, Low Impact
# State Management
for key in ["stage", "history", "client_log", "q_index", "analysis_results", "client_name"]:
    if key not in st.session_state:
        st.session_state[key] = "Stage 1" if key == "stage" else ([] if key in ["history", "client_log"] else (0 if key == "q_index" else ""))

if "ingestion_engine" not in st.session_state:
    st.session_state.ingestion_engine = IngestionEngine()

QUESTIONS = [
    "What is your primary investment goal (e.g., retirement, wealth preservation, capital growth)?",
    "What is your target investment horizon or timeline for these funds?",
    "On a scale of 1-10, how would you describe your risk tolerance during market volatility?",
    "Do you have specific annual income or withdrawal requirements from this portfolio?",
    "Are there any specific tax constraints or large unrealized gains we should manage?",
    "Are there any specific sectors or companies you wish to avoid (ESG or personal preference)?",
    "What is your desired liquidity reserve (cash on hand) for emergencies?",
    "Are there any legacy holdings or assets you strictly wish to retain?"
]

# --- STAGE 1 ---
if st.session_state.stage == "Stage 1":
    st.header("📝 Stage 1: Client Profile Gathering")
    
    # Use a clear variable name here
    client_name_val = st.text_input("Client Name", placeholder="e.g. Alex Rivers")
    uploaded_files = st.file_uploader("Upload Portfolio Statements", accept_multiple_files=True, type=['pdf', 'txt'])
    
    if st.button("Continue to Risk Assessment →"):
        # Check against the correct variable name: client_name_val
        if client_name_val and uploaded_files:
            st.session_state.client_name = client_name_val
            
            with st.spinner("Processing documents..."):
                try:
                    temp_dir = tempfile.mkdtemp()
                    temp_paths = []
                    for f in uploaded_files:
                        path = os.path.join(temp_dir, f.name)
                        with open(path, "wb") as buffer: 
                            buffer.write(f.getbuffer())
                        temp_paths.append(path)
                    
                    st.session_state.ingestion_engine.process_documents(temp_paths)
                    
                    # --- FIX: Initialize the first question here ---
                    st.session_state.history = [{"role": "assistant", "content": QUESTIONS[0]}]
                    st.session_state.q_index = 0
                    st.session_state.stage = "Stage 2"
                    st.rerun()
                except Exception as e:
                    st.error(f"Ingestion failed: {e}")
        else:
            st.warning("Please provide both a Client Name and Portfolio Files.")
# --- STAGE 2 ---
elif st.session_state.stage == "Stage 2":
    st.header("💬 Stage 2: Risk & Goals Assessment")
    
    # 1. Display chat history (Q then A, Q then A)
    for msg in st.session_state.history:
        with st.chat_message(msg["role"]): 
            st.write(msg["content"])
    
    # 2. Progress Bar
    coverage = int((st.session_state.q_index / len(QUESTIONS)) * 100)
    st.progress(coverage / 100, text=f"Assessment Coverage: {coverage}%")

    # 3. Handle Inputs
    if st.session_state.q_index < len(QUESTIONS):
        # chat_input automatically appears at the bottom
        if prompt := st.chat_input("Answer the question above..."):
            # Add USER answer
            st.session_state.history.append({"role": "user", "content": prompt})
            
            # Increment index
            st.session_state.q_index += 1
            
            # If there's a next question, add it immediately so it shows on rerun
            if st.session_state.q_index < len(QUESTIONS):
                next_q = QUESTIONS[st.session_state.q_index]
                st.session_state.history.append({"role": "assistant", "content": next_q})
            
            st.rerun()
    else:
        st.success("✅ Interview Complete. Ready for analysis.")
        if st.button("Launch Analysis →"):
            st.session_state.stage = "Stage 3"
            st.rerun()
   
# --- STAGE 3: VERTICAL ANALYSIS ---
elif st.session_state.stage == "Stage 3":
    st.header("🤖 Stage 3: AI-Powered Analysis")
    if not st.session_state.analysis_results:
        with st.status("Analyzing...") as s:
            init = {"client_name": st.session_state.client_name, "risk_profile": st.session_state.history}
            st.session_state.analysis_results = langgraph_app.invoke(init)
    
    res = st.session_state.analysis_results
    st.subheader("📁 Portfolio Agent")
    st.markdown(res.get('portfolio_analysis', 'N/A'))
    st.divider()
    st.subheader("🛡️ Risk Assessment Agent")
    st.markdown(res.get('risk_assessment', 'N/A'))
    st.divider()
    st.subheader("💡 Investment Recommendation Agent")
    st.markdown(res.get('recommendations', 'N/A'))
    
    if st.button("Continue to Recommendations →"): st.session_state.stage = "Stage 4"; st.rerun()

# --- STAGE 4: SCORES & FINDINGS ---
elif st.session_state.stage == "Stage 4":
    st.header("🎯 Stage 4: Recommendation Scoring")
    res = st.session_state.analysis_results
    m = res.get("metrics", {})
    t = m.get("timeline_used", "Projected")
    
    st.subheader("📊 Financial Metrics")
    f1, f2, f3, f4, f5 = st.columns(5)
    f1.metric("Proj. Annual Return", f"{m.get('proj_return')}%")
    f2.metric(f"Value ({t})", f"${m.get('exp_value')}")
    f3.metric("Impl. Cost", f"${m.get('impl_cost')}")
    f4.metric("Tax Efficiency", f"{m.get('tax_impact')}%")
    f5.metric("Risk-Adj. Improvement", f"+{m.get('risk_adj_imp')}%")

    st.divider()
    ca, cb = st.columns(2)
    with ca:
        st.subheader("🕵️ Agent Findings & Risks")
        st.markdown(res.get('recommendations', 'N/A'))
    with cb:
        st.subheader("📈 Decision Scores")
        fs, im = m.get('feasibility_score', 0), m.get('impact_score', 0)
        st.markdown(f"**Feasibility Score:** :{get_score_color(fs)}[{fs}/100]")
        st.markdown(f"**Impact Score:** :{get_score_color(im)}[{im}/100]")

    if st.button("✅ Implement Strategy"):
        st.session_state.client_log.append({
            "Client": st.session_state.client_name, "Strategy": res.get('suggested_strategy', 'Plan'),
            "Feasibility": fs, "Impact": im, "Proj. Return": f"{m.get('proj_return')}%",
            "Quadrant": get_quadrant(fs, im)
        })
        st.session_state.stage = "Stage 5"; st.rerun()

# --- STAGE 5: DASHBOARD & RESTRUCTURED REPORT ---
elif st.session_state.stage == "Stage 5":
    st.header("📊 Stage 5: Portfolio Dashboard")
    df = pd.DataFrame(st.session_state.client_log)
    
    if not df.empty:
        # Chart and Quadrant logic
        chart = alt.Chart(df).mark_circle(size=150).encode(
            x=alt.X('Feasibility', scale=alt.Scale(domain=[0, 100])),
            y=alt.Y('Impact', scale=alt.Scale(domain=[0, 100])),
            color=alt.Color('Quadrant', scale=alt.Scale(
                domain=['Quick Wins', 'Strategic', 'Fill-ins', 'Low Priority'], 
                range=['#2ecc71', '#3498db', '#f1c40f', '#95a5a6']
            )),
            tooltip=['Client', 'Strategy', 'Proj. Return']
        ).properties(height=400).interactive()
        st.altair_chart(chart, use_container_width=True)
        st.dataframe(df, use_container_width=True)

    st.divider()
    
    # --- COMPREHENSIVE INVESTMENT ADVISORY REPORT ---
    st.header("📄 Comprehensive Investment Advisory Report")
    res = st.session_state.analysis_results
    m = res.get("metrics", {})

    # 1. Executive Summary (150 words)
    st.subheader("📝 Executive Summary")
    exec_summary = res.get('recommendations', 'Summary unavailable.')
    st.write(exec_summary)

    # 2. Current Portfolio (5 Points)
    st.subheader("📁 Current Portfolio")
    port_analysis = res.get('portfolio_analysis', 'Data unavailable.')
    st.markdown(port_analysis)

    # 3. Recommendations (100 words)
    st.subheader("💡General  Recommendations")
    recommendation_text = f"The proposed strategy for {st.session_state.client_name} focuses on {res.get('suggested_strategy', 'Strategic Rebalance')}. We advise a systematic transition toward the target allocation over the next {m.get('timeline_used', '3 years')}. This involves liquidating excess concentrated equity to fund the required liquidity reserves and allocating remaining capital into diversified low-cost index funds and fixed income to improve the portfolio's risk-adjusted yield."
    st.write(recommendation_text)

    # 4. Risk Analysis (100 words)
    st.subheader("🛡️ Risk Analysis")
    risk_text = res.get('risk_assessment', 'Risk details unavailable.')
    st.write(risk_text)

    # 5. Financial Projections (5 Bulletin Points)
    st.subheader("📈 Financial Projections")
    projections_list = f"""
    - **Projected Annual Return:** {m.get('proj_return', 'N/A')}%
    - **Expected Portfolio Value:** ${m.get('exp_value', 'N/A')}
    - **Implementation Cost:** ${m.get('impl_cost', 'N/A')}
    - **Tax Efficiency:** {m.get('tax_impact', 'N/A')}%
    - **Risk-Adjusted Improvement:** +{m.get('risk_adj_imp', 'N/A')}%
    """
    st.markdown(projections_list)

    # Combine for Download (Fixes NameError)
    full_report_for_download = f"""
    COMPREHENSIVE ADVISORY REPORT: {st.session_state.client_name}
    
    EXECUTIVE SUMMARY
    {exec_summary}
    
    CURRENT PORTFOLIO
    {port_analysis}
    
    RECOMMENDATIONS
    {recommendation_text}
    
    RISK ANALYSIS
    {risk_text}
    
    FINANCIAL PROJECTIONS
    {projections_list}
    """

    st.divider()
    
    # Export Section
    c1, c2 = st.columns(2)
    c1.download_button("📥 Download PDF Report", full_report_for_download, file_name=f"{st.session_state.client_name}_Advisory_Report.txt")
    c2.download_button("📥 Download History (CSV)", df.to_csv(index=False), "history.csv")

    if st.button("🔄 Next Client"):
        st.session_state.stage, st.session_state.q_index, st.session_state.history, st.session_state.analysis_results = "Stage 1", 0, [], {}
        st.rerun()