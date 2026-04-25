import os, json, time
from openrouter import OpenRouter
from dotenv import load_dotenv
from typing import TypedDict, Dict, List, Any
from langgraph.graph import StateGraph, END
from config import ACTIVE_MODEL, APP_URL, APP_TITLE
from ingestion import IngestionEngine

load_dotenv()

class AdvisoryState(TypedDict):
    client_name: str
    risk_profile: List[Dict[str, str]] # Full Stage 2 Chat
    portfolio_analysis: str
    risk_assessment: str
    recommendations: str
    metrics: Dict[str, Any]
    suggested_strategy: str

def get_sdk_response(key_env_name, system_prompt, user_prompt):
    api_key = os.getenv(key_env_name)
    if not api_key:
        return "Error: Missing API Key in .env"
    
    try:
        with OpenRouter(api_key=api_key, http_referer=APP_URL, x_open_router_title=APP_TITLE) as client:
            response = client.chat.send(
                model=ACTIVE_MODEL,
                messages=[{"role": "system", "content": system_prompt}, {"role": "user", "content": user_prompt}],
                temperature=0.0,
                top_p=0.9
            )
            if response.choices:
                return response.choices[0].message.content
            return "Error: Provider returned empty response."
    except Exception as e:
        return f"Error: {str(e)}"

def agent_1_portfolio(state: AdvisoryState):
    engine = IngestionEngine()
    retriever = engine.get_retriever()
    docs = retriever.invoke("Portfolio composition") if retriever else []
    context = "\n".join([d.page_content for d in docs])
    
    system = """You are a Portfolio Analyst. Provide ONLY the following metrics. 
    Keep the total report under 200 words.
    **Output Metrics:**
    - Documents analyzed: [Count] files
    - Holdings identified: [Count] securities
    - Asset classes detected: [Count] categories
    - Diversification score: [0-100]"""
    
    result = get_sdk_response("PORTFOLIO_AGENT_KEY", system, f"Data: {context}")
    return {"portfolio_analysis": result}

def agent_2_risk(state: AdvisoryState):
    system = """You are a Risk Officer. Provide ONLY the following metrics. 
    Keep the total report under 200 words.
    **Output Metrics:**
    - Risk metrics calculated: [Count] indicators
    - Compliance checks completed: [Y/Y]
    - Risk events identified: [Count] issues
    - Overall risk score: [0-100]"""
    
    result = get_sdk_response("RISK_AGENT_KEY", system, f"Portfolio: {state['portfolio_analysis']}")
    return {"risk_assessment": result}
def agent_3_investment(state: AdvisoryState):
    interview_history = state.get('risk_profile', [])
    # Logic to find the timeline (3 years) and risk from the interview answers
    # We set a default of "3 years" in case the extraction fails
    user_timeline = "3 years" 
    user_risk = "10/10" 
    
    # OPTIONAL: Actually scan the history to find the real answer
    for msg in interview_history:
        content = msg.get('content', '').lower()
        if 'year' in content:
            user_timeline = msg['content'] # Grab the specific answer
        if 'risk' in content or any(str(i) in content for i in range(1, 11)):
             user_risk = msg['content']

    # 2. NOW DEFINE YOUR PORTFOLIO TEXT
    portfolio_text = state.get('portfolio_analysis', "$140,000")
    interview_context = "\n".join([f"{m['role']}: {m['content']}" for m in interview_history])
    system = f"""You are a Senior Financial Strategist. 
    TASK: Synthesize a 3-year investment strategy and financial projection.
    STRICT LOGIC RULES:
    1. DYNAMIC GROUNDING: Use the 'CURRENT ASSETS DATA' provided in the user prompt as your mathematical baseline.
    2. MAGNITUDE CONSISTENCY: Your 'exp_value' MUST be in the same order of magnitude as the starting assets. 
       (e.g., If assets are ~$100k, the result should be ~$130k, NOT $130 or $130M).
    3. NUMERICAL FORMATS:
       - PROJ_RETURN: Decimal number (e.g., 15.5 for 15.5%%).
       - EXP_VALUE: Raw float representing total dollars (e.g., 145000.0).NEVER add 'M' or 'B'as suffixes.
       - IMPL_COST: Realistic estimate based on portfolio size (typically 0.1%% to 0.5%% of total assets).
    4. SCORE ALIGNMENT: Feasibility and Impact scores MUST be on a 0-100 scale (e.g., 85).

    OUTPUT STRUCTURE:
    - 3 Findings Bullets
    - 3 Risk Bullets
    - Keep narrative under 150 words.
    
    END WITH JSON:
    {{"feasibility_score": int, "impact_score": int, "proj_return": float, "exp_value": float, 
     "impl_cost": int, "tax_impact": int, "risk_adj_imp": int, "suggested_strategy": "Name", "timeline_used": "3 years"}}"""
    # This makes it dynamic for ANY client

    #user = f"CLIENT PORTFOLIO: {portfolio_text}\nINTERVIEW RESPONSES:\n{interview_context}"
    user = f"CLIENT PORTFOLIO: {portfolio_text}\nINTERVIEW RESPONSES:\n{interview_context}"
    # Ensure temperature=0.0 is passed here
    result = get_sdk_response("STRATEGIST_AGENT_KEY", system, user)
    
    try:
        start = result.rfind('{')
        metrics = json.loads(result[start:])
        clean_text = result[:start].strip()
    except:
        metrics = {"error": "JSON_FAIL"}
        clean_text = result

    return {"recommendations": clean_text, "metrics": metrics, "suggested_strategy": metrics.get("suggested_strategy", "Strategy Plan")}
builder = StateGraph(AdvisoryState)
builder.add_node("p_agent", agent_1_portfolio); builder.add_node("r_agent", agent_2_risk); builder.add_node("s_agent", agent_3_investment)
builder.set_entry_point("p_agent"); builder.add_edge("p_agent", "r_agent"); builder.add_edge("r_agent", "s_agent"); builder.add_edge("s_agent", END)
app = builder.compile() 