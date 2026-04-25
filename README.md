# 📈AI Investment Advisory app

This is a multi-agent RAG (Retrieval-Augmented Generation) application built with LangGraph and Streamlit. It analyzes client portfolios, assesses risk through interactive interviews, and generates grounded financial projections.

## 🚀 Getting Started

Follow these steps to reproduce the environment and run the application.

### 1. Clone the Repository
```bash
git clone [https://github.com/AjayK456/AI-Investment-Advisory-agent.git)
cd chartered-vectorial


2. Install Dependencies
It is recommended to use a virtual environment.

Bash
python -m venv venv
# On Windows: venv\Scripts\activate
pip install -r requirements.txt

3. Environment Configuration (.env)
Insert the required API keys into the designated fields for each agent as outlined. These keys are essential to enable secure communication between the agents and their respective LLM providers.

4. Run the Application
Bash
streamlit run app.py