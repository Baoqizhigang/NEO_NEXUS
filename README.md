README Content
- Built on SpoonOS
This project leverages the SpoonOS Core Developer Framework for its graph architecture and MCP integration.
- NEO Nexus is a graph-driven DeFi assistant that analyzes wallet balances, governance participation, and market sentiment, then synthesizes a concise, actionable advisory. It provides a Streamlit UI and a declarative graph engine that orchestrates data gathering and LLM-based insights.
Overview

- Graph orchestration pulls wallet, governance, and market data into a unified state.
- LLM synthesis produces a one‑sentence advisory tailored to the current status.
- Streamlit UI renders assets, metrics, and recommendations for quick decision‑making.
- Optional optimization logic estimates yield loss and suggests governance actions.
Architecture

- Core Flow:
  - analyze_intent extracts wallet_address from input ( neo_nexus/graph_engine.py:144 ).
  - fetch_balance gets balances via real API ( neo_nexus/graph_engine.py:151 ).
  - fetch_governance retrieves voting status ( neo_nexus/graph_engine.py:156 ).
  - fetch_market fetches sentiment/news via MCP Tavily ( neo_nexus/graph_engine.py:161 ).
  - synthesize_report composes context and queries an LLM for the final advisory ( neo_nexus/graph_engine.py:166 ).
- Data Model:
  - NeoState dictates the graph’s shared state and expected keys ( neo_nexus/graph_engine.py:135 ).
- UI:
  - Streamlit app drives rendering and user interaction ( neo_nexus/app.py:333 , neo_nexus/app.py:350 ).
Text Diagram

- Request → StateGraph execution → Parallel investigation → LLM synthesis → UI render
- Nodes:
  - analyze_intent → wallet_address
  - fetch_balance → balance_data
  - fetch_governance → governance_data
  - fetch_market → market_data
  - synthesize_report → final_report , optimization_data
- Edges:
  - Investigations run in parallel and join before synthesis; execution ends at END .
Key Components

- StateGraph builder: build_nexus_graph defines nodes, edges, parallel groups ( neo_nexus/graph_engine.py:212 ).
- Optimization logic: calculate_optimization_strategy estimates daily loss and candidate ( neo_nexus/graph_engine.py:89 ).
- LLM adapter: ChatBot with provider openai , model gpt-4o (used inside synthesize_report ).
- MCP Tavily: Searches crypto news with TAVILY_API_KEY for sentiment ( neo_nexus/graph_engine.py:109 ).
Prerequisites

- Python 3.11+ recommended.
- A virtual environment.
- Internet access for API calls.
Environment Variables

- OPENAI_API_KEY : required for LLM advisory in synthesize_report .
- TAVILY_API_KEY : optional; enables market news sentiment. Without it, the app falls back to neutral sentiment.
Installation

- Create and activate a virtual environment:
  - Windows (PowerShell):
    - python -m venv .venv
    - .venv\Scripts\Activate.ps1
  - Linux/macOS:
    - python -m venv .venv
    - source .venv/bin/activate
- Install dependencies:
  - pip install -r requirements.txt
Configuration

- Create a .env file at project root or set environment variables in your shell:
  - OPENAI_API_KEY=...
  - TAVILY_API_KEY=...
Run

- Streamlit development server:
  - streamlit run neo_nexus/app.py
- Direct script (for basic execution; Streamlit runner is recommended):
  - python neo_nexus/app.py
Project Structure

- neo_nexus/app.py : Streamlit UI entry invoking async main and rendering assets.
- neo_nexus/graph_engine.py : Graph nodes, state definition, and LLM synthesis.
- requirements.txt : Application dependencies.
How It Works

- The UI triggers the graph execution via build_nexus_graph , which:
  - Extracts wallet_address from the user query.
  - Collects balance_data , governance_data , market_data (parallel group).
  - Optionally computes optimization_data when not voting and balance > 0.
  - Calls the LLM to produce a concise final_report .
- The UI renders assets, prices, and the advisory, updating session state as needed.
Troubleshooting

- Missing OPENAI_API_KEY : final_report falls back to a safe advisory.
- Missing TAVILY_API_KEY : market sentiment defaults to neutral.
- Streamlit not installed: ensure streamlit exists in requirements.txt and reinstall.
References

- neo_nexus/graph_engine.py:135 defines NeoState .
- neo_nexus/graph_engine.py:166 implements synthesize_report .
- neo_nexus/app.py:333 defines main .
- neo_nexus/app.py:350 is the script entry point.
- requirements.txt includes streamlit , aiohttp , plotly , pandas , numpy , python-dotenv .